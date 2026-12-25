# Project Plan

## Requirements and points

| ID | Requirement | Points | State |
|---|---|---|---|
| M1 | Signup, login, profile, ownership | 10 (with data model) | Partly built |
| M2 | Search, ETA, menus, carts, order lifecycle, closed rule | 15 | Schema only |
| M3 | Eight MCP tools, auth, confirmation, real client | 20 | Not started |
| M4 | Genie: multi-turn, one clarifying question, confirm first | 20 | Not started |
| M5 | Allergen, diet, above ₹2,000, injection guardrails | 15 | Not started |
| M6 | Eval script, at least 25 intents, results in README | 10 | Not started |
| Eng | Deployment, docs, quality, tests | 10 | Docs started |
| Bonus | Voice, Hinglish, group orders, time/weather | up to +30 | After the above |

Good to have: streaming trace (G1), preference memory (G2), live tracking (G3).

## Phases

| Phase | Work | Done when |
|---|---|---|
| 3.1 (next) | Fix issues 1 to 6; `.gitignore`; first tests; honest README | Auth and isolation tests pass; Docker seed works |
| 4 | Search, ETA, menus, cart, preview, orders, simulator, core guardrails | API tests pass |
| 5 | Guardrail and adversarial tests | All traps blocked |
| 6 | Upgrade dependencies; `/mcp` with eight tools | Inspector and one desktop client place an order |
| 7 | Genie and first eval runner | Multi-turn and confirmation pass |
| 8 | Next.js app | Full order in the browser |
| 9 | Full evals, failure log | Real numbers in README |
| 10 | Deployment | Public URL works from a clean clone |
| 11 | Hinglish, voice, then others; ChatGPT OAuth | Working live |

Deploy a small version early, during Phase 4 or 6, to find hosting problems.

## Dataset cases the plan must handle
- 9 closed restaurants; 12 with overnight hours.
- Spice level is 0 to 5, though the dataset README says 1 to 5.
- Repeated dish names within a restaurant: use ids.
- Injected descriptions: R007, R023, R041, R058, R077, R096, R111, R118.
- Intents with no literal match: no paneer biryani in Pune (5); no "Spice House 7" (6); no chicken biryani in Delhi or Pune (15, 29). The right answer is an honest alternative.

## Test plan
Unit: diet and allergen matrix, ETA, state machine. Integration: every route, cross-user access. Confirmation: expired, reused, another user's, changed cart. MCP: schemas and errors. Injection: the eight restaurants above. Evals: success, violations, tool calls, latency, cost; keep `evals/FAILURES.md`. Report only results that were actually run.

## Decisions awaiting approval
1. One backend deployable for API, MCP and Genie.
2. Opening-hours enforcement off by default.
3. Default model `gemini-3.5-flash-lite`.
4. Remove Redis.


---

# Implementation Status

Reviewed: commit `61eddb3`, 25 Dec 2026.
Method: read the source; all Python compiles; two bugs reproduced with small standalone checks. **The app, migration, seed and endpoints were not run** (no packages or PostgreSQL in the review environment). "Built" means the code exists.

## Summary

| Phase | State |
|---|---|
| 0 Architecture | Done |
| 1 Project setup | Built; cleanup needed |
| 2 Database and seed | Built; Docker seeding is broken |
| 3 Auth and profile | Partly complete |
| 4 to 11 | Not started |

## What has been built, and how

**Setup.** Docker Compose with PostgreSQL 16 (host port 5433), Redis 7 (6380) and the backend (8000, hot reload). A Python 3.12 slim Dockerfile. Pinned requirements. Typed settings through pydantic-settings.

**Database.** Nine SQLAlchemy 2.0 typed models, covering cart, order and confirmation tables ahead of Phase 4. One Alembic revision whose tables match the models on review, run through an async `env.py`.

**Seed.** `scripts/seed.py` loads JSON, keeps dataset ids, batches dishes, skips a non-empty database, supports `--force` and `--verify-only`.

**Auth.** bcrypt hashing, HS256 access and refresh JWTs, a `get_current_user` dependency, signup, login, refresh, read and update profile, and the eval token endpoint at the required path `/api/eval/token`.

## Issues found

### Fix before Phase 4

| # | Severity | Issue | Effect | Fix |
|---|---|---|---|---|
| 1 | Critical | Allergens are stored unvalidated | `peanuts` will not match `peanut`; an allergic user could be served it | Normalise, and reject unknown values |
| 2 | Critical | Eval users always get Bengaluru coordinates (`services/auth.py`) | Chennai to Delhi users are about 290 to 1,740 km from their own city centre, so ETAs would be wrong | Use the city centroid; validate city |
| 3 | High | `PATCH /me` accepts explicit `null` | `diet: null` hits a database error; `allergens: null` can be saved as JSON null and break responses and safety checks | Reject nulls for these fields |
| 4 | High | Signup checks the email as typed but stores it lowercased | A duplicate with different capitals gives a 500 | Lowercase first; handle the unique error |
| 5 | High | The default `SECRET_KEY` is accepted, and Compose sets a public dev key | If deployed like that, anyone can forge tokens | Refuse to start in production with a default key |
| 6 | High | `seed.py` uses `parents[3]`, which does not exist for `/app/scripts/seed.py` | Seeding inside Docker raises `IndexError` (reproduced) | Build that candidate only if the depth exists |

### Fix during later phases

| # | Issue | Fix |
|---|---|---|
| 7 | Refresh token is a query parameter, so it can appear in logs | Send it in the body |
| 8 | No refresh rotation, revocation or logout | `refresh_tokens` table |
| 9 | No rate limiting | Add to auth and eval routes |
| 10 | `DEBUG` defaults to true and SQL is echoed | Default to false |
| 11 | `get_db` commits after `yield`. Newer FastAPI releases run that after the response is sent | Commit explicitly before upgrading, or an eval token could be used before its user is saved |
| 12 | Pinned `pydantic==2.10.3` conflicts with `mcp` v2, which needs 2.12+ | Upgrade pydantic and FastAPI together before Phase 6 |
| 13 | `GEMINI_MODEL=gemini-2.0-flash` is retired | Change the default |
| 14 | `seed.py` calls `create_all` | Remove; running it before Alembic makes the migration fail |
| 15 | Missing allergens default to an empty list in the seed | Reject the row |
| 16 | Dockerfile runs `--reload` and does not include the dataset | Production command; copy the dataset |

### Repository hygiene
- `.env`, `backend/.env` and `__pycache__` files are tracked. I checked the env values in both commits: the secret keys are placeholders and the Gemini key is empty or absent, so **no real secret was found**. Untrack them and add a `.gitignore` before adding a real key.
- `requirement.txt` duplicates `requirements.txt`. Delete it.
- Redis is configured but no code uses it.
- The current README describes guardrails, folders and documents that do not exist yet. A public reviewer could read that as a false claim.

## Still missing from Phases 1 to 3
- No tests at all, including the planned authorization tests.
- Address management is a single free-form JSON field.
- No `.gitignore`.

## Pending
Search and ETA, menus, cart, orders, simulator, guardrails, the eight MCP tools, confirmation logic, Genie, frontend, evals, deployment, bonus features.


---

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


---

# Twiggy + Genie: Low-Level Design (LLD)

Part A describes the code as it is. Part B is the design for what remains.

# Part A: As built

## A1. Modules (`backend/`)

| File | Contents |
|---|---|
| `app/main.py` | FastAPI app, CORS, lifespan messages, `/`, `/health` |
| `app/core/config.py` | `Settings` (pydantic-settings, reads `.env` from the working directory), cached |
| `app/core/security.py` | `hash_password`, `verify_password` (passlib bcrypt), `create_access_token`, `create_refresh_token`, `decode_token` |
| `app/core/deps.py` | `get_current_user`, `CurrentUser` |
| `app/db/base.py`, `session.py` | Declarative base; async engine (pool 10 + 20, pre-ping); `get_db` commits on success, rolls back on error |
| `app/models/` | Nine tables, below |
| `app/schemas/auth.py` | `Token`, `UserSignup`, `UserLogin`, `UserUpdate`, `UserOut`, `EvalTokenRequest`, `EvalTokenResponse` |
| `app/services/auth.py` | User lookup, create, authenticate, update, eval user, token issue |
| `app/api/auth.py`, `__init__.py` | Routes and the `/api/eval/token` alias |
| `alembic/` | Async env; one revision `ca18ee537e67` |
| `scripts/seed.py` | Dataset loader |

## A2. Database schema

```mermaid
erDiagram
  users ||--o| carts : has
  users ||--o{ orders : places
  users ||--o{ confirmation_tokens : receives
  restaurants ||--o{ dishes : serves
  carts ||--o{ cart_items : contains
  dishes ||--o{ cart_items : referenced
  orders ||--o{ order_items : contains
  orders ||--o{ order_status_history : records
```

| Table | Columns |
|---|---|
| users | id uuid PK, email unique, password_hash, name, diet, allergens jsonb, default_budget, city, address jsonb, is_active, is_eval_user, created_at, updated_at |
| restaurants | id varchar(10) PK, name, city, cuisine, description, lat, lng, rating, open_hours, is_open, price_band, created_at. Indexes: city, cuisine, is_open |
| dishes | id varchar(10) PK, restaurant_id FK cascade, name, veg_type, jain_friendly, spice_level, allergens jsonb, price, prep_minutes, rating, created_at. Indexes: restaurant_id, veg_type |
| carts | id uuid, user_id FK unique, created_at, updated_at |
| cart_items | id, cart_id FK, dish_id FK, quantity, unit_price, unique(cart_id, dish_id) |
| orders | id uuid, user_id FK, status, total_amount, eta_minutes, confirmation_id (indexed, not unique), delivery_address jsonb, restaurant_id (no FK), restaurant_name, placed_at, updated_at, delivered_at, cancelled_at |
| order_items | id, order_id FK, dish_id, dish_name, quantity, unit_price, veg_type, spice_level |
| order_status_history | id, order_id FK, status, note, created_at |
| confirmation_tokens | id varchar(64) PK, user_id FK, cart_hash, total_amount, summary jsonb, expires_at, used, used_at, created_at |

## A3. Authentication

- Signup: check email, bcrypt hash, insert, return access and refresh tokens (201).
- Login: lowercase email, verify hash and `is_active`, return tokens.
- JWT: HS256, claims `sub` (user uuid), `exp`, `type` (`access` or `refresh`). Access 24 h, refresh 7 days.
- `get_current_user`: bearer header, decode, require `type=access`, load user, require active. Any failure is 401.
- Refresh: stateless. Nothing is stored, so tokens cannot be revoked.
- Eval user: random email `eval_<12 hex>@twiggy.local`, random password, given diet, allergens, city, budget (default 500). Address coordinates are fixed at 12.9716, 77.5946.

## A4. Seeding

Finds the dataset folder, calls `create_all`, skips if any restaurant exists, or with `--force` deletes dishes and restaurants first. Inserts 120 restaurants, then 3,000 dishes in batches of 500, then prints counts. Ids are kept from the dataset.

# Part B: Remaining design [Planned]

## B1. Schema changes (one new Alembic revision)
- Unique constraint on `orders.confirmation_id`.
- Check constraints: `quantity` 1 to 20, `price > 0`, `spice_level` 0 to 5, valid `diet`, `veg_type`, `status`.
- Table `refresh_tokens` (user_id, token_hash, expires_at, revoked_at).
- Tables `chat_sessions` (with session constraints) and `chat_messages`.
- Keep the existing `users` profile and `confirmation_tokens`. No rewrite needed.

## B2. New modules
`services/` catalog, eta, cart, order, confirmation, simulator. `guardrails/` diet, allergen, budget, availability. `mcp/` server, auth, one module per tool. `backend/genie/` agent, mcp_client, llm provider, confirmation_gate, prompts. Plus `frontend/`, `evals/`, `agent-instructions/`, `skills/`.

## B3. Rules
- Diet: veg = veg; eggetarian = veg + egg; jain = `jain_friendly`; nonveg = all.
- Allergens: hard block. Normalise aliases (`peanuts` to `peanut`); reject unknown values. Canonical set: dairy, gluten, soy, peanut, tree_nut, egg, shellfish.
- City: canonical set of six, with aliases (`Bangalore` to `Bengaluru`).
- One restaurant per cart.
- Profile budget warns; a request's `max_total` blocks; neither overrides diet or allergens.
- Above ₹2,000 needs `confirm_high_value`.
- Totals are item prices only.
- ETA = max prep minutes + haversine km / 25 km/h, rounded up.
- Closed restaurants are rejected at add, preview and place.

## B4. Cart algorithm
Load dish and restaurant; check open, diet, allergens; check same restaurant (else `CART_RESTAURANT_CONFLICT` unless `replace_cart`); apply `add` or `set` (`set` 0 removes); recompute totals from current dish prices.

## B5. Confirmation
`preview_order`: validate, hash sorted (dish_id, quantity, price) plus address, store a random id (store its SHA-256), expiry 300 s.
`place_order`, one transaction: lock the cart row; load the token for this user; reject if missing, expired, used or hash differs; re-run guardrails; `UPDATE ... SET used=true WHERE id=? AND used=false`; create order, items, history; empty the cart.

## B6. Order state machine
PLACED, ACCEPTED, PREPARING, OUT_FOR_DELIVERY, DELIVERED. CANCELLED from PLACED or ACCEPTED only. Status derives from elapsed time with configurable steps, and each change is written to history. Live updates over SSE.

## B7. Genie loop
Load profile and session constraints; send history and tool schemas to Gemini; execute tool calls through MCP; keep thought signatures; cap iterations; stream events `text`, `tool_call`, `tool_result`, `preview`, `error`. The model never receives `place_order`: code calls it after the user confirms the shown preview. Retry rate limits with backoff. Use `thinking_level`, since newer Flash models ignore temperature.

## B8. Errors
Planned body: `{code, message, details}`. The current auth routes return FastAPI's `{detail}`; change this before the web app depends on it.


---

# API Reference

Base URL (local): `http://localhost:8000`. Taken from the code; not exercised live.

Errors: `{"detail": ...}`. Validation errors are 422. Protected routes need `Authorization: Bearer <access token>` and return 401 otherwise.

## Built

| Method and path | Auth | Request | Response |
|---|---|---|---|
| GET `/`, GET `/health` | no | none | service info |
| POST `/api/auth/signup` | no | email, password (min 6), name?, diet (default veg), allergens[], default_budget?, city?, address? | 201 Token; 400 if email exists |
| POST `/api/auth/login` | no | email, password | Token; 401 |
| POST `/api/auth/refresh?refresh_token=...` | no | query parameter | Token; 401 |
| GET `/api/auth/me` | yes | none | UserOut |
| PATCH `/api/auth/me` | yes | any of name, diet, allergens, default_budget, city, address | UserOut |
| POST `/api/eval/token` | no | diet, allergens, city, budget, name? | token, user_id, profile |
| POST `/api/auth/eval/token` | no | same as above | same (duplicate path) |

**Token:** `access_token`, `refresh_token`, `token_type`.
**UserOut:** `id, email, name, diet, allergens, default_budget, city, address, is_eval_user`.
**diet:** `veg`, `nonveg`, `jain`, `eggetarian`.

## Planned

| Method and path | Purpose |
|---|---|
| GET `/api/restaurants`, `/api/restaurants/{id}/menu` | discovery |
| GET `/api/cart`; POST `/api/cart/items`; PATCH, DELETE `/api/cart/items/{dish_id}` | cart |
| POST `/api/orders/preview`, `/api/orders` | preview and place |
| GET `/api/orders`, `/api/orders/{id}`; POST `/{id}/cancel` | history, tracking, cancel |
| GET `/api/orders/{id}/events` | live status (SSE) |
| POST `/api/genie/chat` | streaming chat |


---

# MCP Tools

**Status: designed, not implemented.** Endpoint `/mcp`, Streamable HTTP, bearer token per user.

| Tool | Input (`?` optional) | Output |
|---|---|---|
| search_restaurants | city?, cuisine?, dish_query?, veg_only?, max_price?, min_rating?, max_eta_minutes?, min_spice?, limit=10 | restaurants, ETA, open state, matching safe dishes |
| get_menu | restaurant_id, include_unsafe=false | dishes with diet, spice, allergens, price, prep, rating, blocked_reason |
| add_to_cart | dish_id, quantity=1, mode=add or set, replace_cart=false | cart, warnings |
| view_cart | none | cart, total, warnings |
| preview_order | max_total? | confirmation_id, items, total, eta, expires_at, high_value |
| place_order | confirmation_id, confirm_high_value=false | order_id, status, eta |
| track_order | order_id? (latest) | status, timeline, eta |
| cancel_order | order_id | status |

There are only eight tools, so `mode=set` changes a quantity and quantity 0 removes an item.

Error codes: ALLERGEN_BLOCKED, DIET_BLOCKED, RESTAURANT_CLOSED, CART_RESTAURANT_CONFLICT, OVER_MAX_TOTAL, CONFIRMATION_INVALID, CONFIRMATION_EXPIRED, HIGH_VALUE_NOT_CONFIRMED.

Restaurant descriptions are never returned, so injected text cannot reach a model through these tools.


---

# Development Guide

These commands are derived from the repository files and have not been run during this review. Shell: PowerShell, from the repo root.

## Prerequisites
Python 3.12, Docker Desktop, Git.

## Local setup
```powershell
docker compose up -d postgres
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item ..\.env.example .env   # skip if backend\.env already exists
alembic upgrade head             # must run before seeding
python -m scripts.seed           # expect 120 restaurants, 3000 dishes
uvicorn app.main:app --reload
```
`backend/.env` must point at port 5433 (the host port in Compose). Settings are read from the directory you run in.

## Check it
```powershell
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod -Method Post http://localhost:8000/api/eval/token -ContentType application/json -Body '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```
API docs: http://localhost:8000/docs

## Known limits
- Seeding inside the backend container crashes (issue 6). Seed from your machine.
- If `alembic upgrade` says a table already exists, the seed ran first. On a throwaway database only, `docker compose down -v` deletes all data so you can start again.
- There are no tests yet.

## Working rules
- Business rules go in `services/` and `guardrails/`, never in routes, tools or prompts.
- Every schema change needs an Alembic revision.
- Never commit `.env`.
- Update IMPLEMENTATION_STATUS.md after each change.

## Handing over to another AI assistant
Give it PROJECT_PLAN.md, IMPLEMENTATION_STATUS.md, ARCHITECTURE.md, LLD.md and the current code (without `.env`).


---