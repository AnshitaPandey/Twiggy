"""Streamable HTTP transport at /mcp, with a bearer token per user."""
import uuid
from contextlib import asynccontextmanager
from typing import Optional

from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import Receive, Scope, Send

from app.core.security import decode_token
from app.db.session import AsyncSessionLocal
from app.mcp_server.tools import mcp
from app.services.auth import get_user_by_id


async def _user_id(authorization: str) -> Optional[uuid.UUID]:
    scheme, _, token = authorization.partition(" ")
    payload = decode_token(token.strip()) if scheme.lower() == "bearer" else None
    if not payload or payload.get("type") != "access":
        return None
    try:
        user_id = uuid.UUID(payload.get("sub", ""))
    except (ValueError, TypeError, AttributeError):
        return None
    async with AsyncSessionLocal() as db:
        user = await get_user_by_id(db, user_id)
    return user_id if user and user.is_active else None


class MCPEndpoint:
    def __init__(self) -> None:
        self._manager: Optional[StreamableHTTPSessionManager] = None

    @asynccontextmanager
    async def run(self):
        # Stateless: nothing is shared between requests, so users cannot mix.
        self._manager = StreamableHTTPSessionManager(
            app=mcp._mcp_server, stateless=True, json_response=True
        )
        async with self._manager.run():
            yield

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        user_id = await _user_id(Headers(scope=scope).get("authorization", ""))
        if user_id is None:
            response = JSONResponse(
                {"code": "UNAUTHORIZED", "message": "Send a valid bearer token."},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )
            await response(scope, receive, send)
            return
        scope["twiggy_user_id"] = user_id
        await self._manager.handle_request(scope, receive, send)