# Architecture

## 1. System overview

```mermaid
flowchart LR
    U[User] --> W[Web app<br/>Next.js on Vercel]
    X[External MCP client] -->|bearer token| M
    W -->|REST and SSE| A
    subgraph B[Backend: FastAPI on Render]
        A[REST API]
        G[Genie agent]
        M[MCP server /mcp]
        S[Services and guardrails]
        A --> G
        A --> S
        G -->|MCP protocol, user's token| M
        M --> S
    end
    S --> D[(PostgreSQL)]
    G --> L[Language model providers<br/>Gemini, Groq, Cohere]
    G --> Y[MET Norway weather]
```

The central design choice is that **business rules live in one place**. The REST API and the MCP server are two interfaces over the same services and guardrails, so a rule cannot be enforced on one path and missed on the other. Genie is itself an MCP client: it uses the same tools, with the same user token, as any external client.

| Layer | Location | Responsibility |
|---|---|---|
| Interfaces | `app/api`, `app/mcp_server` | Authentication, input validation, transport |
| Services | `app/services` | Search, cart, preview, orders |
| Guardrails | `app/guardrails` | Diet, allergen, availability, budget and checkout rules |
| Agent | `app/genie` | Model routing, tool loop, conversation rules |
| Persistence | `app/models`, `alembic` | SQLAlchemy models and migrations |

## 2. Ordering flow

```mermaid
sequenceDiagram
    participant U as User
    participant G as Genie
    participant S as MCP server and services
    U->>G: "Two paneer dosas under ₹300"
    G->>S: search_restaurants, add_to_cart
    G->>S: preview_order
    S-->>G: items, total, ETA, address, confirmation_id
    G-->>U: Preview written by code
    U->>G: "yes"
    G->>S: place_order(confirmation_id)
    S->>S: check id, cart, price, address and safety rules again
    S-->>G: order
    G-->>U: Order confirmation
```

### Why the confirmation id lives in code

A prompt instruction such as "always ask before ordering" is a request that a model can misread, forget, or be argued out of. Placing an order spends money, so the requirement is enforced by the server:

- `preview_order` issues a random id. Only its SHA-256 hash is stored, together with a fingerprint of the restaurant, cart lines, prices and delivery address.
- `place_order` rejects an id that is unknown, belongs to another user, has expired (5 minutes by default), was already used, or was replaced by a newer preview.
- It rejects the id if the cart, any price or the address changed after the preview, and runs the checkout rules again.
- Use is recorded with a conditional update, and the order table has a unique constraint on the confirmation, so one confirmation cannot produce two orders.
- Totals above ₹2,000 are refused once, even if the confirmation flag is already set, and succeed only on a later call.

Within Genie there is a second barrier: the model is not given `place_order` at all. The id is held by the application, and only a clear, whole-message "yes" causes the application to call the tool. "Yes, but add one more" is not treated as confirmation.

A server cannot verify that a person actually said yes inside an external MCP client. For those clients it guarantees that a preview took place and that nothing changed since; showing the preview and asking is the client's responsibility, and the server instructions tell clients to do so.

## 3. Genie agent

Each message is handled as follows.

1. **Pending preview.** A clear yes or no is handled by code without calling a model. Any other message discards the pending preview, so an old "yes" cannot apply later.
2. **Constraints.** Allergies, spending limits and vegetarian requests stated in chat are extracted by pattern matching (English and Hinglish) and remembered for the session.
3. **Context.** The model receives the profile, local time and weather, cart, constraints, recent results and the last eight messages.
4. **Tool loop.** Up to five model steps. Code adds the session's constraints to tool arguments before each call.
5. **Reply.** Order previews are written by code from server figures. A reply in an unexpected script is rewritten once.

### Deciding whether to ask or act

| Situation | Behaviour |
|---|---|
| The request names a food, diet, price or time limit | Act, and state any assumption made |
| No food signal ("something nice") | Ask one short question, informed by time and weather |
| A reference with nothing to point to ("make it two" on an empty cart) | Ask one short question |
| Profile facts (diet, allergies, city, budget) | Never asked again |
| Replacing a cart from another restaurant, or clearing it | Ask first; enforced in code |
| Cancelling an order | Only when the message asks to cancel; enforced in code |
| Placing an order | Always preview and wait for yes; enforced in code |

The model judges how vague a request is, following these instructions. Actions that are costly or destructive do not depend on that judgement.

### Model routing

Providers are tried in the order set by `LLM_ORDER`. Each has per-minute, daily and (where applicable) monthly call caps. A failing or rate-limited provider is put on cooldown and the next one is used. If none is available, the user receives a clear message. Each user may send six chat messages a minute.

The model is used for understanding and tool selection. Counting several distinct dishes by price is done by a code step, because models count unreliably.

## 4. Safety rules

| Rule | Enforcement |
|---|---|
| Diet and allergens | Unsafe dishes are removed from search and menus, refused at add to cart, and checked again at preview and placement. Unreadable allergen data or an unknown diet blocks the dish. |
| Allergies named for one request | Can only add to the profile's allergies, never remove them |
| Spending limit stated by the user | Hard limit: the preview fails above it |
| Default profile budget | Warning on the cart and preview |
| Orders above ₹2,000 | Additional confirmation |
| Closed or out-of-city restaurants | Orders refused |
| Prompt injection in restaurant data | Descriptions are never returned; the prompt also treats tool results as data |
| Isolation between users | Every cart, order, confirmation and session is scoped to the authenticated user; the MCP transport is stateless |

The `is_open` flag is always enforced. Published opening hours are enforced only when `ENFORCE_OPEN_HOURS` is set.

## 5. Data model

```mermaid
erDiagram
    users ||--o| carts : has
    users ||--o{ orders : places
    users ||--o{ confirmation_tokens : receives
    restaurants ||--o{ dishes : offers
    carts ||--o{ cart_items : contains
    dishes ||--o{ cart_items : "added as"
    orders ||--o{ order_items : contains
    orders ||--o{ order_status_history : records
```

Order items store the dish name and price at the time of ordering, so history does not change when the catalogue does. The catalogue holds 120 restaurants and 3,000 dishes.

**Estimated delivery time** is preparation time plus straight-line distance at a configurable speed (25 km/h by default).

**Order status** progresses through `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`, one step every 30 seconds by default, to simulate fulfilment. It is calculated from elapsed time when the order is read, so no background worker is needed. Cancellation is possible while the order is `PLACED` or `ACCEPTED`.

## 6. Web app

The Next.js app provides sign-up and login, streaming chat with a tool-call trace, a cart panel, order tracking with cancellation, profile editing and voice. It reaches the backend only through the public API. Replies arrive over server-sent events as events (tool call, result, preview, order, message); the reply text is delivered whole rather than token by token.

## 7. Known limitations

- Genie conversation state is held in the backend's memory and is lost on restart. Carts and orders are stored in the database.
- Chat history is kept in the browser and does not follow the user to another device.
- Allergy detection from chat text is pattern-based. Allergies recorded in the profile are the reliable control.
- Language model caps are counted in a local file, which suits a single server instance.
- Weather and time suggestions depend on an external service and are omitted when it is unavailable.
- Group orders, "your usual" recommendations and order updates pushed into the chat are not provided. The orders page refreshes every ten seconds instead.