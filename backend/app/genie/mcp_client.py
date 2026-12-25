"""A small MCP client for our own stateless /mcp endpoint, using the user's token."""
import itertools
import json
from typing import Any, Optional


class MCPClient:
    def __init__(self, app: Any, token: str, url: Optional[str] = None) -> None:
        import httpx

        # With no URL the request goes to this same app in memory, but still through
        # the real MCP protocol and token check.
        if url:
            self._http = httpx.AsyncClient(timeout=30)
            self._url = url
        else:
            self._http = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), timeout=30)
            self._url = "http://genie.internal/mcp"
        self._headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json, text/event-stream",
        }
        self._ids = itertools.count(1)

    async def _rpc(self, method: str, params: dict) -> dict:
        response = await self._http.post(
            self._url,
            json={"jsonrpc": "2.0", "id": next(self._ids), "method": method, "params": params},
            headers=self._headers,
        )
        response.raise_for_status()
        body = response.json()
        if "error" in body:
            raise RuntimeError(body["error"].get("message", "MCP error"))
        return body["result"]

    async def list_tools(self) -> list[dict]:
        return (await self._rpc("tools/list", {}))["tools"]

    async def call(self, name: str, arguments: dict) -> tuple[Optional[dict], Optional[dict]]:
        """Return (data, None) on success or (None, error) on a tool error."""
        result = await self._rpc("tools/call", {"name": name, "arguments": arguments})
        if not result.get("isError"):
            return result["structuredContent"], None
        text = result["content"][0]["text"]
        try:
            return None, json.loads(text[text.index("{"):])
        except ValueError:
            return None, {"code": "TOOL_ERROR", "message": text[:300]}

    async def close(self) -> None:
        await self._http.aclose()