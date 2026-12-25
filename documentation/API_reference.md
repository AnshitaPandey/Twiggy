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