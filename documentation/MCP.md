# MCP server

| | |
|---|---|
| Endpoint | `https://twiggy-backend-xspo.onrender.com/mcp` |
| Transport | Streamable HTTP, stateless, JSON responses |
| Authentication | `Authorization: Bearer <access token>`, one token per user |

A request without a valid token receives status 401. Obtain a test token as described in the [README](../README.md#get-a-test-token).

## Tools

Each tool publishes typed input and output schemas. `?` marks an optional input.

| Tool | Input | Output |
|---|---|---|
| `search_restaurants` | `city?`, `cuisine?`, `dish_query?`, `veg_only?`, `max_price?`, `min_rating?`, `max_eta_minutes?`, `min_spice?`, `limit?` (1 to 20, default 10), `exclude_allergens?`, `name?`, `sort_by?` | Restaurants with dishes safe for the user |
| `get_menu` | `restaurant_id`, `exclude_allergens?` | Safe dishes and the number hidden |
| `add_to_cart` | `dish_id`, `quantity?` (0 to 20, default 1), `mode?` (`add` or `set`), `replace_cart?`, `exclude_allergens?` | Cart |
| `view_cart` | none | Cart and warnings |
| `preview_order` | `max_total?`, `exclude_allergens?` | `confirmation_id`, items, total, ETA, address, `high_value`, warnings |
| `place_order` | `confirmation_id`, `confirm_high_value?` (strict boolean) | Order |
| `track_order` | `order_id?` (latest if omitted) | Order and timeline |
| `cancel_order` | `order_id` | Order |

With `mode: "set"`, `add_to_cart` changes a quantity; 0 removes the dish. A restaurant requested by `name` is returned even if it is closed or has nothing safe, so the client can say so.

## Ordering sequence

1. Build the cart with `add_to_cart`.
2. Call `preview_order`.
3. Show the preview to the user and wait for a clear yes.
4. Call `place_order` with the returned `confirmation_id`.

A total above ₹2,000 is refused on the first `place_order`, even with `confirm_high_value` set. Ask the user about the amount, then call again with `confirm_high_value: true`.

## Error codes

Tool errors are returned as JSON with `code`, `message` and `details`.

| Code | Meaning |
|---|---|
| `ALLERGEN_BLOCKED`, `DIET_BLOCKED` | The dish conflicts with the user's allergies or diet |
| `RESTAURANT_CLOSED` | The restaurant is not taking orders |
| `OUT_OF_DELIVERY_AREA` | The restaurant is in another city |
| `CART_RESTAURANT_CONFLICT` | The cart holds another restaurant's dishes |
| `EMPTY_CART`, `DISH_NOT_FOUND`, `ITEM_NOT_IN_CART`, `ORDER_NOT_FOUND` | The requested item does not exist |
| `OVER_MAX_TOTAL` | The total exceeds `max_total` |
| `CONFIRMATION_INVALID`, `CONFIRMATION_EXPIRED` | Preview the order again |
| `HIGH_VALUE_NOT_CONFIRMED` | Ask the user to confirm the amount |
| `CANNOT_CANCEL` | The order has progressed too far |

## Connecting a client

**MCP Inspector**

```bash
npx @modelcontextprotocol/inspector --cli https://twiggy-backend-xspo.onrender.com/mcp \
  --transport http --header "Authorization: Bearer <token>" --method tools/list
```

**Claude Desktop**, through the `mcp-remote` bridge, in `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "twiggy": {
      "command": "npx",
      "args": [
        "mcp-remote",
        "https://twiggy-backend-xspo.onrender.com/mcp",
        "--header",
        "Authorization:${AUTH_HEADER}"
      ],
      "env": { "AUTH_HEADER": "Bearer <token>" }
    }
  }
}
```

The free hosting tier can take a short while to answer the first request after a period of inactivity.