# MCP Tools

Endpoint `/mcp`, Streamable HTTP (stateless, JSON responses), bearer token per user.

| Tool | Input (`?` optional) | Output |
|---|---|---|
| search_restaurants | city?, cuisine?, dish_query?, veg_only?, max_price?, min_rating?, max_eta_minutes?, min_spice?, limit=10, exclude_allergens?, name?, sort_by? | restaurants with safe dishes |
| get_menu | restaurant_id, exclude_allergens? | menu |
| add_to_cart | dish_id, quantity=1, mode=add or set, replace_cart=false, exclude_allergens? | cart |
| view_cart | none | cart and warnings |
| preview_order | max_total?, exclude_allergens? | confirmation_id, items, total, ETA, address, high_value |
| place_order | confirmation_id, confirm_high_value=false (strict boolean) | order |
| track_order | order_id? (latest) | order and timeline |
| cancel_order | order_id | order |

`mode=set` changes a quantity; 0 removes. A restaurant asked for by `name` is returned even when closed or when nothing is safe.

Error codes include ALLERGEN_BLOCKED, DIET_BLOCKED, RESTAURANT_CLOSED, OUT_OF_DELIVERY_AREA, CART_RESTAURANT_CONFLICT, OVER_MAX_TOTAL, CONFIRMATION_INVALID, CONFIRMATION_EXPIRED, HIGH_VALUE_NOT_CONFIRMED, CANNOT_CANCEL.

A total above ₹2,000 is refused on the first `place_order`, even with the flag set. A server cannot prove that a person said yes in an external client. Descriptions are never returned.

## Connecting
Get a token from `POST /api/eval/token`. Inspector:
```
npx @modelcontextprotocol/inspector --cli http://localhost:8000/mcp --transport http --header "Authorization: Bearer <token>" --method tools/list
```
Claude Desktop connects through the `mcp-remote` bridge with the same header.