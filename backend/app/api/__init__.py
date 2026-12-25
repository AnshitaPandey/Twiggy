from fastapi import APIRouter

from app.api.auth import router as auth_router
from app.api.cart import router as cart_router
from app.api.orders import router as orders_router
from app.api.restaurants import router as restaurants_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(cart_router)
api_router.include_router(orders_router)
api_router.include_router(restaurants_router)

# Also expose the eval endpoint at the exact required path
from app.api.auth import create_eval_token
from app.api.genie import router as genie_router
from app.schemas.auth import EvalTokenRequest, EvalTokenResponse
from app.db.session import get_db
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

eval_router = APIRouter(tags=["eval"])

@eval_router.post("/api/eval/token", response_model=EvalTokenResponse)
async def eval_token_alias(data: EvalTokenRequest, db: AsyncSession = Depends(get_db)):
    return await create_eval_token(data, db)

api_router.include_router(eval_router)
api_router.include_router(genie_router)