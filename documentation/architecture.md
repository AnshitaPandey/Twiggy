# Twiggy + Genie: High-Level Design (HLD)

Code reviewed: commit `61eddb3` ("authentication added"), 25 Dec 2026.
Labels: **[Built]** in the code, **[Planned]** not written yet.

## 1. Goal
A food ordering system with three parts: a commerce backend, an MCP server for external assistants, and Genie, a web chat agent that uses the same MCP tools.

## 2. System view

```mermaid
flowchart TB
  EXT[Claude Desktop, Cursor, Inspector] -->|Bearer token| MCP
  WEB[Next.js web app - Planned] -->|REST and SSE| API
  subgraph BE[One FastAPI deployable]
    API[REST API - auth Built]
    GENIE[Genie agent - Planned]
    MCP[/mcp server - Planned/]
    SVC[Service layer - auth Built]
    GENIE -->|MCP over HTTP, user token| MCP
    API --> SVC
    MCP --> SVC
  end
  GENIE --> LLM[Gemini API]
  SVC --> DB[(PostgreSQL - Built)]
```

## 3. Components

| Component | Responsibility | State |
|---|---|---|
| REST API | HTTP interface | Auth and health only |
| Service layer | All business rules | Auth only |
| Guardrails | Diet, allergen, budget, closed restaurant | Planned |
| MCP server | Eight typed tools | Planned |
| Genie | Language understanding, tool loop, confirmation gate | Planned |
| Web app | Auth, chat, cart, tracking | Planned |
| PostgreSQL | All persistent state | Schema and seed built |

## 4. Key decisions

| Decision | Reason | State |
|---|---|---|
| Async SQLAlchemy with asyncpg | Non-blocking I/O for chat streaming | Built |
| JWT access and refresh tokens | One token works for REST and MCP | Built (refresh needs hardening) |
| Profile stored on `users` | One profile per user, no join | Built |
| Dataset ids as primary keys | The graders' tests use R001 and D0001 | Built |
| One deployable for API, MCP and Genie | One URL, one cold start | Proposed, awaiting your approval |
| Drop Redis | Postgres can do single-use confirmation; no code uses Redis | Proposed |
| `is_open` alone blocks orders; hours check off by default | Tests at night should not fail | Proposed |
| `gemini-3.5-flash-lite` by default | Free-tier quota; the configured `gemini-2.0-flash` is retired | Proposed |

## 5. Main flows

### 5.1 Eval token [Built]
`POST /api/eval/token` creates a new user from the given profile and returns a JWT.

### 5.2 Ordering [Planned]

```mermaid
sequenceDiagram
  participant U as User
  participant A as Genie or external assistant
  participant M as MCP
  participant S as Services
  U->>A: spicy, under 300, no peanuts
  A->>M: search_restaurants, get_menu, add_to_cart
  M->>S: guardrail checks
  A->>M: preview_order
  M-->>A: summary and confirmation_id
  A->>U: show preview, ask
  U->>A: yes
  A->>M: place_order(confirmation_id)
  M->>S: verify, consume id, create order
```

## 6. Security model
- Every query is scoped to the user id taken from the token. [Built for `/me`; Planned for cart and orders]
- Rules are enforced in services, never only in prompts. [Planned]
- Restaurant descriptions are untrusted. MCP responses will omit them. [Planned]
- A confirmation id proves a preview happened, not that a human agreed. Genie will hold back `place_order` until the user confirms. External clients rely on their own tool approval. [Planned]

## 7. Deployment [Planned]
Vercel for the web app, Render or Railway for the backend, Neon for PostgreSQL. Check free-tier limits before choosing.

## 8. External client limits
Cursor and Inspector can send a bearer header. Claude Desktop needs the `mcp-remote` bridge. ChatGPT custom connectors need OAuth, so ChatGPT support comes after the mandatory work.