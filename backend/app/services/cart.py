"""All cart changes go through here, for REST now and MCP later."""
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.catalog import with_extra_allergens
from app.core.config import settings
from app.core.errors import AppError
from app.guardrails.availability import accepting_orders
from app.guardrails.budget import budget_warnings
from app.guardrails.diet import blocked_reason
from app.models.cart import Cart, CartItem
from app.models.dish import Dish
from app.models.user import User
from app.schemas.cart import CartLine, CartOut
from app.services.cart_rules import new_quantity
from app.services.catalog import delivery_point
from app.services.eta import distance_km, eta_minutes

_BLOCK_MESSAGES = {
    "ALLERGEN_BLOCKED": "This dish contains one of your allergens.",
    "DIET_BLOCKED": "This dish does not fit your diet.",
}


async def load_cart(db: AsyncSession, user_id) -> Optional[Cart]:
    result = await db.execute(
        select(Cart)
        .where(Cart.user_id == user_id)
        .options(
            selectinload(Cart.items).selectinload(CartItem.dish).selectinload(Dish.restaurant)
        )
        .execution_options(populate_existing=True)
    )
    return result.scalar_one_or_none()


async def lock_user(db: AsyncSession, user_id) -> None:
    """Make simultaneous cart changes by one user wait for each other."""
    await db.execute(select(User.id).where(User.id == user_id).with_for_update())


def _find_line(cart: Optional[Cart], dish_id: str) -> Optional[CartItem]:
    if cart is None:
        return None
    return next((item for item in cart.items if item.dish_id == dish_id), None)


async def view_cart(db: AsyncSession, user: User) -> CartOut:
    cart = await load_cart(db, user.id)
    if cart is None or not cart.items:
        return CartOut()

    restaurant = cart.items[0].dish.restaurant
    lines: list[CartLine] = []
    warnings: list[str] = []
    for item in sorted(cart.items, key=lambda entry: entry.dish_id):
        dish = item.dish
        # Re-checked on every view: the profile may have changed since the add.
        reason = blocked_reason(
            user.diet, user.allergens, dish.veg_type, dish.jain_friendly, dish.allergens
        )
        if reason:
            warnings.append(f"{reason}: remove {dish.name} ({dish.id}) before ordering.")
        lines.append(
            CartLine(
                dish_id=dish.id,
                name=dish.name,
                quantity=item.quantity,
                unit_price=dish.price,
                line_total=dish.price * item.quantity,
                blocked_reason=reason,
            )
        )

    total = sum(line.line_total for line in lines)
    if not accepting_orders(
        restaurant.is_open, restaurant.open_hours, settings.ENFORCE_OPEN_HOURS
    ):
        warnings.append(f"RESTAURANT_CLOSED: {restaurant.name} is not taking orders.")
    if restaurant.city != user.city:
        warnings.append(f"OUT_OF_DELIVERY_AREA: {restaurant.name} is in {restaurant.city}.")
    warnings.extend(budget_warnings(total, user.default_budget))

    lat, lng = await delivery_point(db, user, restaurant.city)
    km = distance_km(lat, lng, restaurant.lat, restaurant.lng)
    prep = max(item.dish.prep_minutes for item in cart.items)
    return CartOut(
        restaurant_id=restaurant.id,
        restaurant_name=restaurant.name,
        items=lines,
        subtotal=total,
        total=total,
        eta_minutes=eta_minutes(prep, km, settings.DELIVERY_SPEED_KMH),
        warnings=warnings,
    )


async def change_item(
    db: AsyncSession,
    user: User,
    dish_id: str,
    quantity: int,
    mode: str = "add",
    replace_cart: bool = False,
    exclude_allergens: Optional[list[str]] = None,
) -> CartOut:
    dish_id = dish_id.strip().upper()
    await lock_user(db, user.id)
    cart = await load_cart(db, user.id)
    line = _find_line(cart, dish_id)

    # Removing is always allowed, even if the dish or restaurant is now blocked.
    if mode == "set" and quantity == 0:
        if line is None:
            raise AppError("ITEM_NOT_IN_CART", f"{dish_id} is not in your cart.", 404)
        cart.items.remove(line)
        await db.commit()
        return await view_cart(db, user)

    result = await db.execute(
        select(Dish).where(Dish.id == dish_id).options(selectinload(Dish.restaurant))
    )
    dish = result.scalar_one_or_none()
    if dish is None:
        raise AppError("DISH_NOT_FOUND", f"No dish {dish_id}.", 404)
    restaurant = dish.restaurant
    if not accepting_orders(
        restaurant.is_open, restaurant.open_hours, settings.ENFORCE_OPEN_HOURS
    ):
        raise AppError("RESTAURANT_CLOSED", f"{restaurant.name} is not taking orders.", 409)
    if restaurant.city != user.city:
        raise AppError(
            "OUT_OF_DELIVERY_AREA",
            f"{restaurant.name} is in {restaurant.city}; your city is {user.city or 'not set'}.",
            409,
        )
    allergens = with_extra_allergens(user.allergens, exclude_allergens)
    reason = blocked_reason(
        user.diet, allergens, dish.veg_type, dish.jain_friendly, dish.allergens
    )
    if reason:
        raise AppError(reason, _BLOCK_MESSAGES[reason], 409, {"dish_id": dish.id})

    other = next(
        (i for i in (cart.items if cart else []) if i.dish.restaurant_id != restaurant.id), None
    )
    if other is not None and not replace_cart:
        raise AppError(
            "CART_RESTAURANT_CONFLICT",
            f"Your cart has items from {other.dish.restaurant.name}. "
            "Set replace_cart to start a new cart.",
            409,
            {"current_restaurant_id": other.dish.restaurant_id},
        )
    target = new_quantity(line.quantity if line else 0, quantity, mode)

    if cart is None:
        cart = Cart(user_id=user.id, items=[])
        db.add(cart)
    elif other is not None:
        cart.items.clear()
        line = None

    if line is None:
        cart.items.append(CartItem(dish_id=dish.id, quantity=target, unit_price=dish.price))
    else:
        line.quantity = target
        line.unit_price = dish.price
    await db.commit()
    return await view_cart(db, user)


async def clear_cart(db: AsyncSession, user: User) -> CartOut:
    await lock_user(db, user.id)
    cart = await load_cart(db, user.id)
    if cart is not None:
        cart.items.clear()
    await db.commit()
    return CartOut()