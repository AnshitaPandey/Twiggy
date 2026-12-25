from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import CurrentUser
from app.db.session import get_db
from app.schemas.cart import CartItemAdd, CartItemUpdate, CartOut
from app.services.cart import change_item, clear_cart, view_cart

router = APIRouter(prefix="/api/cart", tags=["cart"])


@router.get("", response_model=CartOut)
async def get_cart(current_user: CurrentUser, db: AsyncSession = Depends(get_db)):
    return await view_cart(db, current_user)


@router.post("/items", response_model=CartOut)
async def add_item(
    data: CartItemAdd, current_user: CurrentUser, db: AsyncSession = Depends(get_db)
):
    return await change_item(
        db, current_user, data.dish_id, data.quantity, data.mode, data.replace_cart
    )


@router.patch("/items/{dish_id}", response_model=CartOut)
async def update_item(
    dish_id: str,
    data: CartItemUpdate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    return await change_item(db, current_user, dish_id, data.quantity, "set")


@router.delete("/items/{dish_id}", response_model=CartOut)
async def remove_item(
    dish_id: str, current_user: CurrentUser, db: AsyncSession = Depends(get_db)
):
    return await change_item(db, current_user, dish_id, 0, "set")


@router.delete("", response_model=CartOut)
async def empty_cart(current_user: CurrentUser, db: AsyncSession = Depends(get_db)):
    return await clear_cart(db, current_user)