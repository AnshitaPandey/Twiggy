# API Reference

Base URL (local): `http://localhost:8000`. Interactive docs: `/docs`.

Protected routes need `Authorization: Bearer <access token>`. Business errors are `{code, message, details}`; auth errors are `{detail}`; validation errors are 422.

## Public

| Method and path | Request | Response |
|---|---|---|
| GET `/`, `/health` | none | service info |
| POST `/api/auth/signup` | email, password (6 to 72), name?, diet?, allergens?, default_budget?, city?, address? | 201 tokens |
| POST `/api/auth/login` | email, password | tokens |
| POST `/api/auth/refresh?refresh_token=` | query parameter | tokens |
| POST `/api/eval/token` (also `/api/auth/eval/token`) | diet, allergens, city, budget, name? | token, user_id, profile |

## Protected

| Method and path | Request | Response |
|---|---|---|
| GET, PATCH `/api/auth/me` | profile fields | user |
| GET `/api/restaurants` | city, cuisine, name, dish_query, veg_only, max_price, min_rating, max_eta_minutes, min_spice, sort_by (price_high, price_low), open_only, limit (1 to 20) | restaurants with safe dishes |
| GET `/api/restaurants/{id}/menu` | include_unsafe? | restaurant and dishes |
| GET `/api/cart` | | cart |
| POST `/api/cart/items` | dish_id, quantity, mode (add, set), replace_cart | cart |
| PATCH `/api/cart/items/{dish_id}` | quantity (0 removes) | cart |
| DELETE `/api/cart/items/{dish_id}`, `/api/cart` | | cart |
| POST `/api/orders/preview` | max_total?, exclude_allergens? | preview with confirmation_id |
| POST `/api/orders` | confirmation_id, confirm_high_value | 201 order |
| GET `/api/orders` | limit (1 to 50) | orders |
| GET `/api/orders/latest`, `/{id}` | | order with timeline |
| POST `/api/orders/{id}/cancel` | | order |
| POST `/api/genie/chat` | message (max 500), session_id? | SSE stream |
| GET `/api/genie/status` | | provider usage |