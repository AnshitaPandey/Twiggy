# MCP Tools

**Status: implemented** in `backend/app/mcp_server/`. Endpoint `/mcp`, Streamable HTTP, bearer token per user.

| Tool | Input (`?` optional) | Output |
|---|---|---|
| search_restaurants | city?, cuisine?, dish_query?, veg_only?, max_price?, min_rating?, max_eta_minutes?, min_spice?, limit=10, exclude_allergens? | restaurants, ETA, open state, matching safe dishes |
| get_menu | restaurant_id, exclude_allergens? | dishes with diet, spice, allergens, price, prep, rating, blocked_reason |
| add_to_cart | dish_id, quantity=1, mode=add or set, replace_cart=false, exclude_allergens? | cart, warnings |
| view_cart | none | cart, total, warnings |
| preview_order | max_total?, exclude_allergens? | confirmation_id, items, total, eta, expires_at, high_value |
| place_order | confirmation_id, confirm_high_value=false | order_id, status, eta |
| track_order | order_id? (latest) | status, timeline, eta |
| cancel_order | order_id | status |

There are only eight tools, so `mode=set` changes a quantity and quantity 0 removes an item.

Error codes: ALLERGEN_BLOCKED, DIET_BLOCKED, RESTAURANT_CLOSED, CART_RESTAURANT_CONFLICT, OVER_MAX_TOTAL, CONFIRMATION_INVALID, CONFIRMATION_EXPIRED, HIGH_VALUE_NOT_CONFIRMED, UNKNOWN_ALLERGEN.

A total above ₹2,000 is refused on the first `place_order`, even with the flag set. A spending limit the user states is passed as `max_total` and enforced at preview; going over the profile budget only warns. The limit of the ₹2,000 check: a server cannot prove that a person said yes in an external client.

Restaurant descriptions are never returned, so injected text cannot reach a model through these tools.