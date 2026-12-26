# Twiggy + Genie: Low-Level Design (LLD)

As of commit `8180701`, plus the Phase 8 web app.

## 1. Backend modules (`backend/app/`)

| Path | Contents |
|---|---|
| `main.py` | App, CORS, `/mcp` route, `AppError` handler, health |
| `core/` | `config`, `security` (bcrypt, JWT), `deps`, `errors`, `catalog` (allergen and city values) |
| `db/`, `models/` | Async SQLAlchemy session and models |
| `schemas/` | Pydantic contracts: auth, catalog, cart, order, genie |
| `services/` | `auth`, `catalog`, `matching`, `eta`, `cart`, `cart_rules`, `order`, `order_rules`, `confirmation_rules` |
| `guardrails/` | `diet`, `budget`, `availability`, `checkout` |
| `api/` | `auth`, `restaurants`, `cart`, `orders`, `genie` |
| `mcp_server/` | `http` (auth, transport), `tools` |
| `genie/` | `agent`, `rules`, `picker`, `llm`, `mcp_client` |

Other: `alembic/` (revisions `ca18ee537e67`, `b4c1d2e3f4a5`), `scripts/seed.py`, `scripts/chat.py`, `tests/`.

## 2. Database

| Table | Main columns |
|---|---|
| users | id, email (unique), password_hash, name, diet, allergens, default_budget, city, address, is_active, is_eval_user |
| restaurants | id (R001), name, city, cuisine, description, lat, lng, rating, open_hours, is_open, price_band |
| dishes | id (D0001), restaurant_id, name, veg_type, jain_friendly, spice_level, allergens, price, prep_minutes, rating |
| carts, cart_items | one cart per user; unique (cart_id, dish_id) |
| orders | user_id, status, total_amount, eta_minutes, confirmation_id (unique), delivery_address, restaurant |
| order_items, order_status_history | price snapshot and timeline |
| confirmation_tokens | id (SHA-256), user_id, cart_hash, total_amount, summary, expires_at, used |

Check constraints cover diet, veg type, price above 0, spice 0 to 5, quantity 1 to 20 and order status.

## 3. Business rules
- Diet: veg = veg; eggetarian = veg and egg; jain = `jain_friendly` veg; nonveg = all.
- Allergens: dairy, egg, gluten, peanut, shellfish, soy, tree_nut. Aliases are normalised; unreadable data blocks the dish.
- Cities: Bengaluru, Chennai, Delhi, Hyderabad, Mumbai, Pune. Orders only within the user's city.
- One restaurant per cart. Quantity at most 20. Removal is always allowed.
- Totals are item prices only. Profile budget warns; `max_total` blocks; above ₹2,000 needs a second confirmation.
- ETA: longest prep time plus haversine distance at 25 km/h, rounded up.

## 4. Preview and place
**Preview:** lock the user, check the cart, price it, apply `max_total`, retire older tokens, store a new token hash with a cart fingerprint (restaurant, lines, address). Expiry 300 s.

**Place:** lock the user, check the token (exists, this user, unused, unexpired), recompute the fingerprint, re-run checkout rules, apply the high-value rule, mark used with a conditional update, create the order, empty the cart.

`exclude_allergens` applies to the preview; place rechecks the profile allergens and requires the cart to be unchanged.

## 5. Order lifecycle
PLACED, ACCEPTED, PREPARING, OUT_FOR_DELIVERY, DELIVERED, one step every 30 s (`ORDER_STEP_SECONDS`). Steps are recorded when an order is read. Cancel is allowed in PLACED and ACCEPTED.

## 6. Genie
- **Session** (in memory, lost on restart): last 8 messages, chat allergens, spending limit, veg-only flag, pending preview, last results.
- **Turn:** a clear yes or no to a pending preview is handled by code. "Clear the cart" is handled by code. Otherwise the model runs up to 5 steps.
- **Guards:** `place_order` hidden; allergies and limit injected into tool calls; replacing or clearing the cart and cancelling need the user's consent.
- **Local tools:** `clear_cart`, `pick_dishes` (N different dishes by price from one restaurant), both built on MCP calls.
- **Events:** `session`, `tool_call`, `tool_result`, `preview`, `order`, `message`, `error`, `done`.
- **Providers:** per-minute 8; daily caps Gemini 200, Groq 90, Cohere 30; Cohere 600 a month. A failed provider cools down and the next is tried. Counts are saved in `.llm_usage.json`. An empty reply is retried once.
- **User limit:** 6 messages a minute.

## 7. Web app (`frontend/`)
Next.js and plain CSS. `app/page.tsx` (chat, cart, orders), `app/Login.tsx`, `lib/api.ts` (fetch and SSE). Token in `localStorage`. Cart and orders refresh every 10 s. `NEXT_PUBLIC_API_URL` defaults to `http://localhost:8000`.