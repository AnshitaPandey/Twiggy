"""Genie end to end over real MCP and database, with a scripted model (uses no quota)."""
import json

from fastapi.testclient import TestClient

from app.api.genie import get_llm
from app.main import app


class ScriptedLLM:
    def __init__(self) -> None:
        self.steps = [("add_to_cart", {"dish_id": "D0001"}), ("preview_order", {})]

    async def chat(self, messages, tools):
        name, arguments = self.steps.pop(0)
        call = {"id": name, "type": "function",
                "function": {"name": name, "arguments": json.dumps(arguments)}}
        return {"tool_calls": [call]}, "scripted"


def say(client: TestClient, auth: dict, text: str) -> list[dict]:
    body = client.post("/api/genie/chat", json={"message": text, "session_id": "s1"}, headers=auth).text
    return [json.loads(line[6:]) for line in body.splitlines() if line.startswith("data: ")]


def test_preview_then_yes_places_the_order(client: TestClient) -> None:
    token = client.post("/api/eval/token", json={"city": "Bengaluru"}).json()["token"]
    auth = {"Authorization": f"Bearer {token}"}
    llm = ScriptedLLM()
    app.dependency_overrides[get_llm] = lambda: llm
    try:
        first = say(client, auth, "order a mysore masala dosa")
        assert any(e["type"] == "preview" for e in first), first
        assert client.get("/api/orders", headers=auth).json()["count"] == 0
        second = say(client, auth, "yes")
        assert any(e["type"] == "order" for e in second), second
        assert client.get("/api/orders", headers=auth).json()["count"] == 1
    finally:
        app.dependency_overrides.clear()


def test_chat_needs_a_token(client: TestClient) -> None:
    assert client.post("/api/genie/chat", json={"message": "hi"}).status_code == 401