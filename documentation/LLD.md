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