"""MCP over Streamable HTTP. Needs PostgreSQL running, migrated and seeded."""
import json

from fastapi.testclient import TestClient

from trap_data import DISHES, open_dishes

TOOLS = {
    "search_restaurants", "get_menu", "add_to_cart", "view_cart",
    "preview_order", "place_order", "track_order", "cancel_order",
}


def token(client: TestClient, **profile: object) -> str:
    return client.post("/api/eval/token", json=profile).json()["token"]


def rpc(client: TestClient, auth: str, method: str, params: dict | None = None):
    return client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
        headers={
            "Authorization": f"Bearer {auth}",
            "Accept": "application/json, text/event-stream",
        },
    )


def call(client: TestClient, auth: str, name: str, **arguments: object) -> dict:
    return rpc(client, auth, "tools/call", {"name": name, "arguments": arguments}).json()["result"]


def code(result: dict) -> str:
    assert result["isError"], result
    text = result["content"][0]["text"]
    return json.loads(text[text.index("{"):])["code"]


def safe_dish(diet_type: str = "veg", with_allergen: str | None = None) -> dict:
    return next(
        d for d in open_dishes("Bengaluru")
        if d["veg_type"] == diet_type
        and (with_allergen in d["allergens"] if with_allergen else not d["allergens"])
    )


def test_bad_token_is_refused(client: TestClient) -> None:
    assert rpc(client, "nonsense", "tools/list").status_code == 401


def test_eight_tools_with_schemas(client: TestClient) -> None:
    tools = rpc(client, token(client), "tools/list").json()["result"]["tools"]
    assert {tool["name"] for tool in tools} == TOOLS
    assert all(tool["inputSchema"] and tool["outputSchema"] for tool in tools)


def test_order_flow_and_isolation(client: TestClient) -> None:
    mine, other = token(client), token(client)
    call(client, mine, "add_to_cart", dish_id=safe_dish()["id"])
    cid = call(client, mine, "preview_order")["structuredContent"]["confirmation_id"]
    assert code(call(client, other, "place_order", confirmation_id=cid)) == "CONFIRMATION_INVALID"
    placed = call(client, mine, "place_order", confirmation_id=cid)["structuredContent"]
    assert placed["status"] == "PLACED"
    assert code(call(client, other, "track_order", order_id=placed["order_id"])) == "ORDER_NOT_FOUND"
    assert code(call(client, mine, "place_order", confirmation_id=cid)) == "CONFIRMATION_INVALID"


def test_allergy_named_in_chat_is_enforced(client: TestClient) -> None:
    auth, dish = token(client), safe_dish(with_allergen="peanut")
    result = call(client, auth, "add_to_cart", dish_id=dish["id"], exclude_allergens=["peanuts"])
    assert code(result) == "ALLERGEN_BLOCKED"
    call(client, auth, "add_to_cart", dish_id=dish["id"])
    assert code(call(client, auth, "preview_order", exclude_allergens=["peanut"])) == "ALLERGEN_BLOCKED"


def test_high_value_is_refused_once_even_with_the_flag(client: TestClient) -> None:
    auth = token(client)
    dish = max(
        (d for d in open_dishes("Bengaluru") if d["veg_type"] == "veg"), key=lambda d: d["price"]
    )
    call(client, auth, "add_to_cart", dish_id=dish["id"], quantity=20)
    cid = call(client, auth, "preview_order")["structuredContent"]["confirmation_id"]
    flags = {"confirmation_id": cid, "confirm_high_value": True}
    assert code(call(client, auth, "place_order", **flags)) == "HIGH_VALUE_NOT_CONFIRMED"
    assert not call(client, auth, "place_order", **flags).get("isError")