from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import CurrentUser
from app.db.session import get_db
from app.schemas.order import OrderList, OrderOut, PlaceOrderRequest, PreviewOut, PreviewRequest
from app.services import order as orders

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.post("/preview", response_model=PreviewOut)
async def preview(
    current_user: CurrentUser,
    data: Optional[PreviewRequest] = None,
    db: AsyncSession = Depends(get_db),
):
    data = data or PreviewRequest()
    return await orders.preview_order(db, current_user, data.max_total, data.exclude_allergens)


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
async def place(
    data: PlaceOrderRequest, current_user: CurrentUser, db: AsyncSession = Depends(get_db)
):
    return await orders.place_order(
        db, current_user, data.confirmation_id, data.confirm_high_value,
    )


@router.get("", response_model=OrderList)
async def history(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    limit: int = Query(default=20, ge=1, le=50),
):
    return await orders.list_orders(db, current_user, limit)


# Must stay above "/{order_id}", or "latest" would be read as an id.
@router.get("/latest", response_model=OrderOut)
async def latest(current_user: CurrentUser, db: AsyncSession = Depends(get_db)):
    return await orders.track_order(db, current_user)


@router.get("/{order_id}", response_model=OrderOut)
async def track(order_id: str, current_user: CurrentUser, db: AsyncSession = Depends(get_db)):
    return await orders.track_order(db, current_user, order_id)


@router.post("/{order_id}/cancel", response_model=OrderOut)
async def cancel(order_id: str, current_user: CurrentUser, db: AsyncSession = Depends(get_db)):
    return await orders.cancel_order(db, current_user, order_id)