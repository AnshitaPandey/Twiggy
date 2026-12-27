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

## How to add the MCP server to Claude and other tools

You need the server URL and an access token:

- **URL:** `https://twiggy-backend-xspo.onrender.com/mcp`
- **Token:** see [Get a test token](../README.md#get-a-test-token)

Replace `<token>` below with your token. Tokens expire after 24 hours; after that, request a new one and update the configuration. Keep the token private and do not commit configuration files that contain it.

### Claude Desktop

Claude Desktop connects through the `mcp-remote` bridge, which requires [Node.js](https://nodejs.org).

1. Open **Settings → Developer → Edit Config** to open `claude_desktop_config.json`.
2. Add the server. If the file already has `mcpServers`, add `twiggy` inside it.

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

3. Quit Claude Desktop completely and open it again.
4. In a new chat, check that the `twiggy` tools are listed, then ask: "Find me a vegetarian dinner under ₹300 on Twiggy."

### Claude on the web (custom connector)

This route works only if the **Add custom connector** dialog offers **Request headers**, which is in beta and not available to every account. The server uses bearer tokens, not OAuth.

1. Open **Customize → Connectors → Add custom connector**.
2. Enter the server URL.
3. Choose **No sign-in**, then add a request header named `authorization` with the value `Bearer <token>`.

### Claude Code

```bash
claude mcp add --transport http twiggy https://twiggy-backend-xspo.onrender.com/mcp \
  --header "Authorization: Bearer <token>"
```

Check the connection with `claude mcp list`, or `/mcp` inside Claude Code.

### Cursor

Add the server to `~/.cursor/mcp.json` (all projects) or `.cursor/mcp.json` (one project):

```json
{
  "mcpServers": {
    "twiggy": {
      "url": "https://twiggy-backend-xspo.onrender.com/mcp",
      "headers": { "Authorization": "Bearer <token>" }
    }
  }
}
```

### VS Code (GitHub Copilot)

Set an environment variable named `TWIGGY_TOKEN` to your token, then add the server to `~/.copilot/mcp-config.json`:

```json
{
  "mcpServers": {
    "twiggy": {
      "type": "http",
      "url": "https://twiggy-backend-xspo.onrender.com/mcp",
      "headers": { "Authorization": "Bearer ${TWIGGY_TOKEN}" },
      "tools": ["*"]
    }
  }
}
```

Restart VS Code after setting the variable.

### MCP Inspector

```bash
npx @modelcontextprotocol/inspector --cli https://twiggy-backend-xspo.onrender.com/mcp \
  --transport http --header "Authorization: Bearer <token>" --method tools/list
```

### Other clients

Any client that supports Streamable HTTP and custom headers can connect using the URL and the `Authorization: Bearer <token>` header. Clients that support only local servers can use `mcp-remote` as shown for Claude Desktop.

The free hosting tier can take a short while to answer the first request after a period of inactivity.

## Demo

[![Watch the demo](https://drive.google.com/thumbnail?id=1Z6NyTCTiAHoqk8XYB6E6-Z8bv-j_fASH&sz=w1000)](https://drive.google.com/file/d/1Z6NyTCTiAHoqk8XYB6E6-Z8bv-j_fASH/view)

[Watch the demo video](https://drive.google.com/file/d/1Z6NyTCTiAHoqk8XYB6E6-Z8bv-j_fASH/view)