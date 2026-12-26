# Twiggy + Genie: High-Level Design (HLD)

As of commit `8180701` (Phase 7), 26 Dec 2026. Phase 8 (web app) is being integrated.

## 1. Goal
Food ordering through three parts: a commerce backend, an MCP server for external assistants, and Genie, a chat agent that uses the same MCP tools.

## 2. System view

```mermaid
flowchart TB
  EXT[Claude Desktop, Cursor, Inspector] -->|Bearer token| MCP
  WEB[Next.js web app, port 3000] -->|REST and SSE, JWT| API
  CLI[scripts/chat.py] -->|SSE| API
  subgraph BE[One FastAPI process, port 8000]
    API[REST API]
    GENIE[Genie agent]
    MCP[/mcp server/]
    SVC[Services and guardrails]
    API --> GENIE
    GENIE -->|MCP, user's token, in memory| MCP
    API --> SVC
    MCP --> SVC
  end
  GENIE --> LLM[Gemini, then Groq, then Cohere]
  SVC --> DB[(PostgreSQL 16)]
```

## 3. Components

| Component | Responsibility | State |
|---|---|---|
| REST API | Auth, discovery, cart, orders, chat | Built |
| Services and guardrails | Every business rule | Built |
| MCP server | Eight typed tools, per-user bearer auth | Built; used from Claude Desktop |
| Genie | Tool loop, chat constraints, confirmation gate | Built; verified live with Gemini |
| Web app | Signup, chat, cart, confirm, order status | Integrating |
| Eval runner | Sample intents, metrics | Not built |
| Deployment | Hosted services | Not done |

## 4. Key decisions

| Decision | Reason |
|---|---|
| One deployable for API, MCP and Genie | One URL and one cold start |
| Rules live in services and guardrails | REST and MCP cannot drift apart |
| Genie reaches data only through `/mcp` | Same path as external assistants |
| Confirmation ids stored as hashes in Postgres | Single use and expiry without Redis |
| Order status computed from elapsed time | No background worker; restarts are safe |
| `is_open` blocks orders; hours check off by default | Tests at night do not fail |
| One OpenAI-style client for three LLM providers | No vendor SDKs, easy fallback |
| Quota caps in code | Free keys must not be exhausted |
| `place_order` hidden from the model | Only a user's yes can place an order in Genie |

## 5. Ordering flow

```mermaid
sequenceDiagram
  participant U as User
  participant G as Genie
  participant L as LLM
  participant M as MCP
  U->>G: spicy, under 300
  G->>L: history, rules, tool list (no place_order)
  L-->>G: search, add_to_cart, preview_order
  G->>M: tool calls, with allergies and limit added by code
  M-->>G: preview and confirmation_id
  G->>U: summary written by code
  U->>G: yes
  G->>M: place_order (no LLM call)
  M-->>G: order
```

## 6. Security and safety
- Every query is scoped to the authenticated user.
- Allergens and diet block at add, preview and place. Unknown values are rejected.
- Orders above ₹2,000 are refused once, then need a second yes.
- Restaurant descriptions are never returned by the API or MCP, so injected text cannot reach a model.
- A confirmation id proves a preview happened, not that a person agreed. Genie enforces the yes in code. External clients rely on their own tool approval.
- Production start fails with a public or short `SECRET_KEY`.

## 7. Deployment (planned)
A web host for the frontend, a container host for the backend, managed PostgreSQL. Free-tier limits still need checking. ChatGPT connectors would need OAuth, which is not built.