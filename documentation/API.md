# REST API reference

| | |
|---|---|
| Production base URL | `https://twiggy-backend-xspo.onrender.com` |
| Local base URL | `http://localhost:8000` |
| Interactive reference | `/docs` |

Protected routes require `Authorization: Bearer <access token>`. Access tokens last 24 hours and refresh tokens 7 days.

## Errors

Business errors have the form `{"code": "...", "message": "...", "details": {}}`. Authentication errors have the form `{"detail": "..."}`. Invalid input returns status 422.

## Public endpoints

| Method and path | Request | Response |
|---|---|---|
| GET `/`, `/health` | none | Service information |
| POST `/api/auth/signup` | `email`, `password` (6 to 72 characters), `address` (`{"line1": "..."}`, required), `name?`, `diet?` (default `veg`), `allergens?`, `default_budget?`, `city?` | 201, tokens |
| POST `/api/auth/login` | `email`, `password` | Tokens |
| POST `/api/auth/refresh?refresh_token=…` | query parameter | Tokens |
| POST `/api/eval/token` (also `/api/auth/eval/token`) | `diet`, `allergens`, `city`, `budget`, `name?` | `token`, `user_id`, `profile` |

## Profile

| Method and path | Request | Response |
|---|---|---|
| GET `/api/auth/me` | none | User |
| PATCH `/api/auth/me` | Any profile field | User |

An address, when sent, must have a non-blank `line1`. Changing city without giving an address clears the saved address.

## Restaurants

| Method and path | Query parameters | Response |
|---|---|---|
| GET `/api/restaurants` | `city`, `cuisine`, `name`, `dish_query`, `veg_only`, `max_price`, `min_rating`, `max_eta_minutes`, `min_spice`, `sort_by` (`price_high`, `price_low`), `open_only` (default true), `limit` (1 to 20) | Restaurants with dishes safe for the user |
| GET `/api/restaurants/{id}/menu` | `include_unsafe?` | Restaurant and dishes; unsafe dishes, if requested, carry a `blocked_reason` |

## Cart

| Method and path | Request | Response |
|---|---|---|
| GET `/api/cart` | none | Cart with warnings |
| POST `/api/cart/items` | `dish_id`, `quantity` (0 to 20), `mode` (`add`, `set`), `replace_cart` | Cart |
| PATCH `/api/cart/items/{dish_id}` | `quantity` (0 removes) | Cart |
| DELETE `/api/cart/items/{dish_id}` | none | Cart |
| DELETE `/api/cart` | none | Empty cart |

A cart holds dishes from one restaurant.

## Orders

| Method and path | Request | Response |
|---|---|---|
| POST `/api/orders/preview` | `max_total?`, `exclude_allergens?` | Items, total, ETA, address, warnings, `confirmation_id`, `expires_at` |
| POST `/api/orders` | `confirmation_id`, `confirm_high_value` (strict boolean) | 201, order |
| GET `/api/orders` | `limit` (1 to 50) | Orders |
| GET `/api/orders/latest` | none | Latest order with timeline |
| GET `/api/orders/{id}` | none | Order with timeline |
| POST `/api/orders/{id}/cancel` | none | Order |

## Genie

| Method and path | Request | Response |
|---|---|---|
| POST `/api/genie/chat` | `message` (up to 500 characters), `session_id?` | Server-sent events |
| GET `/api/genie/status` | none | Local context and model provider usage |

Chat is limited to six messages per user per minute. Each event is a JSON object with a `type`:

| Type | Meaning |
|---|---|
| `session` | Session id to send with the next message |
| `tool_call` | A tool is being called |
| `tool_result` | Outcome of the call |
| `usage` | Token counts for one model call |
| `preview` | Order preview awaiting confirmation |
| `order` | Order placed |
| `message` | Genie's reply |
| `error` | A safe error message |
| `done` | End of the response |