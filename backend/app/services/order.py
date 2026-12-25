"""Preview, place, track and cancel. REST uses this now; MCP will call the same functions."""
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.catalog import with_extra_allergens
from app.core.config import settings
from app.core.errors import AppError
from app.guardrails.budget import HIGH_VALUE_LIMIT, budget_warnings
from app.guardrails.checkout import check_checkout
from app.models.cart import Cart
from app.models.order import ConfirmationToken, Order, OrderItem, OrderStatusHistory
from app.models.user import User
from app.schemas.order import OrderLine, OrderList, OrderOut, PreviewOut, StatusEvent
from app.services import confirmation_rules as rules
from app.services.cart import load_cart, lock_user
from app.services.catalog import delivery_point
from app.services.eta import distance_km, eta_minutes
from app.services.order_rules import can_cancel, pending_transitions


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


async def _quote(db: AsyncSession, user: User, cart: Cart) -> dict:
    """Current prices, address, ETA and fingerprint of a non-empty cart."""
    restaurant = cart.items[0].dish.restaurant
    lines = [
        OrderLine(
            dish_id=item.dish.id,
            name=item.dish.name,
            quantity=item.quantity,
            unit_price=item.dish.price,
            line_total=item.dish.price * item.quantity,
        )
        for item in sorted(cart.items, key=lambda entry: entry.dish_id)
    ]
    lat, lng = await delivery_point(db, user, restaurant.city)
    address = {**(user.address or {}), "city": restaurant.city, "lat": lat, "lng": lng}
    km = distance_km(lat, lng, restaurant.lat, restaurant.lng)
    prep = max(item.dish.prep_minutes for item in cart.items)
    return {
        "restaurant": restaurant,
        "lines": lines,
        "total": sum(line.line_total for line in lines),
        "eta": eta_minutes(prep, km, settings.DELIVERY_SPEED_KMH),
        "address": address,
        "fingerprint": rules.cart_fingerprint(
            restaurant.id,
            [(line.dish_id, line.quantity, line.unit_price) for line in lines],
            address,
        ),
    }


async def preview_order(
    db: AsyncSession, user: User, max_total: Optional[int] = None,
    exclude_allergens: Optional[list[str]] = None,
) -> PreviewOut:
    await lock_user(db, user.id)
    cart = await load_cart(db, user.id)
    check_checkout(
        user,
        cart.items if cart else [],
        settings.ENFORCE_OPEN_HOURS,
        with_extra_allergens(user.allergens, exclude_allergens),
    )
    quote = await _quote(db, user, cart)
    total = quote["total"]
    rules.check_max_total(total, max_total)

    # Only the newest preview stays valid.
    await db.execute(
        update(ConfirmationToken)
        .where(ConfirmationToken.user_id == user.id, ConfirmationToken.used.is_(False))
        .values(used=True)
    )
    confirmation_id = rules.new_confirmation_id()
    expires_at = utcnow() + timedelta(seconds=settings.CONFIRMATION_TOKEN_EXPIRE_SECONDS)
    db.add(
        ConfirmationToken(
            id=rules.confirmation_key(confirmation_id),
            user_id=user.id,
            cart_hash=quote["fingerprint"],
            total_amount=total,
            summary={"items": [line.model_dump() for line in quote["lines"]]},
            expires_at=expires_at,
        )
    )
    await db.commit()

    return PreviewOut(
        confirmation_id=confirmation_id,
        expires_at=expires_at,
        restaurant_id=quote["restaurant"].id,
        restaurant_name=quote["restaurant"].name,
        items=quote["lines"],
        total=total,
        eta_minutes=quote["eta"],
        delivery_address=quote["address"],
        high_value=total > HIGH_VALUE_LIMIT,
        warnings=budget_warnings(total, user.default_budget),
    )


async def place_order(
    db: AsyncSession, user: User, confirmation_id: str, confirm_high_value: bool = False,
) -> OrderOut:
    # The user lock makes a double click wait, then find the confirmation already used.
    await lock_user(db, user.id)
    key = rules.confirmation_key(confirmation_id)
    token = (
        await db.execute(
            select(ConfirmationToken).where(
                ConfirmationToken.id == key, ConfirmationToken.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    now = utcnow()
    rules.check_token(token, now)

    cart = await load_cart(db, user.id)
    if cart is None or not cart.items:
        rules.check_unchanged(token, None)
    quote = await _quote(db, user, cart)
    rules.check_unchanged(token, quote["fingerprint"])
    check_checkout(user, cart.items, settings.ENFORCE_OPEN_HOURS)
    summary = token.summary or {}
    try:
        rules.check_high_value(
            quote["total"], bool(summary.get("high_value_asked")), confirm_high_value
        )
    except AppError:
        token.summary = {**summary, "high_value_asked": True}
        await db.commit()  # remember that the caller has now been told
        raise

    consumed = await db.execute(
        update(ConfirmationToken)
        .where(ConfirmationToken.id == key, ConfirmationToken.used.is_(False))
        .values(used=True, used_at=now)
    )
    if consumed.rowcount != 1:
        raise AppError("CONFIRMATION_INVALID", "This confirmation was already used.", 409)

    order = Order(
        id=uuid.uuid4(),
        user_id=user.id,
        status="PLACED",
        total_amount=quote["total"],
        eta_minutes=quote["eta"],
        confirmation_id=key,
        delivery_address=quote["address"],
        restaurant_id=quote["restaurant"].id,
        restaurant_name=quote["restaurant"].name,
        placed_at=now,
        updated_at=now,
        delivered_at=None,
        cancelled_at=None,
        items=[
            OrderItem(
                dish_id=item.dish.id,
                dish_name=item.dish.name,
                quantity=item.quantity,
                unit_price=item.dish.price,
                veg_type=item.dish.veg_type,
                spice_level=item.dish.spice_level,
            )
            for item in cart.items
        ],
        status_history=[OrderStatusHistory(status="PLACED", created_at=now)],
    )
    db.add(order)
    cart.items.clear()
    await db.commit()
    return _order_out(order)


def _order_out(order: Order) -> OrderOut:
    return OrderOut(
        order_id=order.id,
        status=order.status,
        restaurant_id=order.restaurant_id,
        restaurant_name=order.restaurant_name,
        items=[
            OrderLine(
                dish_id=item.dish_id,
                name=item.dish_name,
                quantity=item.quantity,
                unit_price=item.unit_price,
                line_total=item.unit_price * item.quantity,
            )
            for item in sorted(order.items, key=lambda entry: entry.dish_id)
        ],
        total=order.total_amount,
        eta_minutes=order.eta_minutes,
        delivery_address=order.delivery_address,
        placed_at=order.placed_at,
        delivered_at=order.delivered_at,
        cancelled_at=order.cancelled_at,
        can_cancel=can_cancel(order.status),
        timeline=[
            StatusEvent(status=event.status, at=event.created_at)
            for event in sorted(order.status_history, key=lambda entry: entry.created_at)
        ],
    )


def _simulate(order: Order, now: datetime) -> None:
    """Move the order forward to where it should be by now, recording each step."""
    if not settings.ORDER_SIMULATOR_ENABLED:
        return
    for status, at in pending_transitions(
        order.status, order.placed_at, now, settings.ORDER_STEP_SECONDS
    ):
        order.status = status
        order.updated_at = at
        if status == "DELIVERED":
            order.delivered_at = at
        order.status_history.append(OrderStatusHistory(status=status, created_at=at))


async def _load_orders(
    db: AsyncSession, user: User, order_id: Optional[uuid.UUID] = None, limit: int = 1
) -> list[Order]:
    """This user's orders, newest first, locked so a step is never recorded twice."""
    query = select(Order).where(Order.user_id == user.id)
    if order_id is not None:
        query = query.where(Order.id == order_id)
    query = (
        query.order_by(Order.placed_at.desc(), Order.id)
        .limit(limit)
        .options(selectinload(Order.items), selectinload(Order.status_history))
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return list((await db.execute(query)).scalars().all())


async def _find_order(db: AsyncSession, user: User, order_id: Optional[str]) -> Order:
    """order_id=None means the latest order."""
    parsed = None
    if order_id is not None:
        try:
            parsed = uuid.UUID(order_id)
        except ValueError:
            raise AppError("ORDER_NOT_FOUND", "No such order.", 404)
    orders = await _load_orders(db, user, parsed)
    if not orders:
        raise AppError("ORDER_NOT_FOUND", "No such order.", 404)
    return orders[0]


async def track_order(db: AsyncSession, user: User, order_id: Optional[str] = None) -> OrderOut:
    order = await _find_order(db, user, order_id)
    _simulate(order, utcnow())
    await db.commit()
    return _order_out(order)


async def list_orders(db: AsyncSession, user: User, limit: int = 20) -> OrderList:
    orders = await _load_orders(db, user, limit=limit)
    now = utcnow()
    for order in orders:
        _simulate(order, now)
    await db.commit()
    return OrderList(count=len(orders), orders=[_order_out(order) for order in orders])


async def cancel_order(db: AsyncSession, user: User, order_id: str) -> OrderOut:
    order = await _find_order(db, user, order_id)
    now = utcnow()
    _simulate(order, now)
    if not can_cancel(order.status):
        status = order.status
        await db.commit()  # keep the steps the simulator just recorded
        raise AppError(
            "CANNOT_CANCEL", f"An order that is {status} cannot be cancelled.", 409,
            {"status": status},
        )
    order.status = "CANCELLED"
    order.cancelled_at = now
    order.updated_at = now
    order.status_history.append(OrderStatusHistory(status="CANCELLED", created_at=now))
    await db.commit()
    return _order_out(order)