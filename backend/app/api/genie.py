import json
import time
import uuid
from collections import OrderedDict

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import CurrentUser
from app.core.errors import AppError
from app.db.session import get_db
from app.genie.agent import Session, run_turn
from app.genie.context import right_now
from app.genie.llm import LLMUnavailable, router_from_settings
from app.genie.mcp_client import MCPClient
from app.schemas.genie import ChatRequest

router = APIRouter(prefix="/api/genie", tags=["genie"])

# Held in memory: a restart clears conversations, though carts and orders stay.
_sessions: "OrderedDict[tuple[str, str], Session]" = OrderedDict()
_recent: dict[str, list[float]] = {}
_llm = router_from_settings(settings)
MESSAGES_PER_MINUTE = 6


def get_llm():
    return _llm


def _limit(user_id: str) -> None:
    now = time.monotonic()
    stamps = [t for t in _recent.get(user_id, []) if now - t < 60]
    if len(stamps) >= MESSAGES_PER_MINUTE:
        raise AppError("RATE_LIMITED", "Please wait a minute before sending more.", 429)
    _recent[user_id] = stamps + [now]


@router.post("/chat")
async def chat(
    data: ChatRequest,
    request: Request,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    llm=Depends(get_llm),
):
    user_id = str(current_user.id)
    _limit(user_id)
    profile = {
        "diet": current_user.diet,
        "allergens": current_user.allergens,
        "city": current_user.city,
        "budget": current_user.default_budget,
    }
    await db.commit()  # release the connection before the long-running stream
    profile["right_now"] = await right_now(profile["city"])

    session_id = data.session_id or uuid.uuid4().hex
    session = _sessions.setdefault((user_id, session_id), Session())
    _sessions.move_to_end((user_id, session_id))
    while len(_sessions) > 500:
        _sessions.popitem(last=False)
    token = request.headers["authorization"].split(" ", 1)[1]

    def sse(event: dict) -> str:
        return f"data: {json.dumps(event, ensure_ascii=False, default=str)}\n\n"

    async def stream():
        yield sse({"type": "session", "session_id": session_id})
        tools = MCPClient(request.app, token, settings.GENIE_MCP_URL)
        try:
            async with session.lock:  # two quick "yes" messages run one after the other
                async for event in run_turn(session, data.message, profile, llm, tools):
                    yield sse(event)
        except LLMUnavailable as error:
            yield sse({"type": "error", "message": str(error)})
        except Exception as error:  # never leak internals to the browser
            print(f"Genie error: {type(error).__name__}: {error}")
            yield sse({"type": "error", "message": "Something went wrong. Please try again."})
        finally:
            await tools.close()
        yield sse({"type": "done"})

    return StreamingResponse(stream(), media_type="text/event-stream")


@router.get("/status")
async def status(current_user: CurrentUser, llm=Depends(get_llm)):
    return {"right_now": await right_now(current_user.city), "providers": llm.status()}
