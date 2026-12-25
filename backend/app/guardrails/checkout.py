"""Rules re-checked at preview and again at place, because things change in between."""
from typing import Any, Sequence

from app.core.errors import AppError
from app.guardrails.availability import accepting_orders
from app.guardrails.diet import blocked_reason


def check_checkout(
    user: Any,
    items: Sequence[Any],
    enforce_hours: bool,
    allergens: Sequence[str] | None = None,
) -> None:
    """items are cart items with .dish and .dish.restaurant loaded."""
    if not items:
        raise AppError("EMPTY_CART", "Your cart is empty.", 409)
    if len({item.dish.restaurant_id for item in items}) > 1:
        raise AppError("CART_RESTAURANT_CONFLICT", "A cart can hold one restaurant only.", 409)

    restaurant = items[0].dish.restaurant
    if not accepting_orders(restaurant.is_open, restaurant.open_hours, enforce_hours):
        raise AppError("RESTAURANT_CLOSED", f"{restaurant.name} is not taking orders.", 409)
    if restaurant.city != user.city:
        raise AppError(
            "OUT_OF_DELIVERY_AREA",
            f"{restaurant.name} is in {restaurant.city}; your city is {user.city or 'not set'}.",
            409,
        )
    for item in items:
        dish = item.dish
        reason = blocked_reason(
            user.diet,
            user.allergens if allergens is None else list(allergens),
            dish.veg_type, dish.jain_friendly, dish.allergens
        )
        if reason:
            raise AppError(
                reason,
                f"Remove {dish.name} ({dish.id}) before ordering.",
                409,
                {"dish_id": dish.id},
            )