"""No database needed."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace as NS

import pytest

from app.core.errors import AppError
from app.guardrails.checkout import check_checkout
from app.services import confirmation_rules as rules
from app.services.order_rules import can_cancel, pending_transitions

NOW = datetime(2026, 12, 25, 12, 0, tzinfo=timezone.utc)


def code_of(action) -> str:
    with pytest.raises(AppError) as caught:
        action()
    return caught.value.code


def token(**changes) -> NS:
    values = {"used": False, "expires_at": NOW + timedelta(minutes=5), "cart_hash": "a" * 64}
    return NS(**{**values, **changes})


def test_confirmation_ids_are_random_and_stored_hashed() -> None:
    first, second = rules.new_confirmation_id(), rules.new_confirmation_id()
    assert first != second
    assert len(rules.confirmation_key(first)) == 64
    assert rules.confirmation_key(first) != first


def test_token_must_exist_be_unused_and_unexpired() -> None:
    rules.check_token(token(), NOW)
    assert code_of(lambda: rules.check_token(None, NOW)) == "CONFIRMATION_INVALID"
    assert code_of(lambda: rules.check_token(token(used=True), NOW)) == "CONFIRMATION_INVALID"
    expired = token(expires_at=NOW)
    assert code_of(lambda: rules.check_token(expired, NOW)) == "CONFIRMATION_EXPIRED"


def test_fingerprint_covers_quantity_price_and_address() -> None:
    def mark(lines, lat=12.9) -> str:
        return rules.cart_fingerprint("R001", lines, {"lat": lat})

    base = mark([("D0001", 1, 343), ("D0003", 2, 343)])
    assert base == mark([("D0003", 2, 343), ("D0001", 1, 343)])  # order does not matter
    assert base != mark([("D0001", 2, 343), ("D0003", 2, 343)])
    assert base != mark([("D0001", 1, 300), ("D0003", 2, 343)])
    assert base != mark([("D0001", 1, 343), ("D0003", 2, 343)], lat=13.0)
    rules.check_unchanged(token(cart_hash=base), base)
    for other in (None, "b" * 64):
        assert code_of(lambda: rules.check_unchanged(token(), other)) == "CONFIRMATION_INVALID"


def test_limits() -> None:
    rules.check_max_total(300, 300)
    rules.check_max_total(9999, None)
    assert code_of(lambda: rules.check_max_total(301, 300)) == "OVER_MAX_TOTAL"
    rules.check_high_value(2000, False, False)
    rules.check_high_value(2001, True, True)
    for asked, flag in ((False, True), (True, False)):
        assert code_of(
            lambda: rules.check_high_value(2001, asked, flag)
        ) == "HIGH_VALUE_NOT_CONFIRMED"


def item(**changes) -> NS:
    shop = NS(name="Cafe", city="Pune", is_open=True, open_hours="10:00-22:00")
    values = {
        "id": "D1", "name": "Dosa", "restaurant_id": "R1", "restaurant": shop,
        "veg_type": "veg", "jain_friendly": False, "allergens": [],
    }
    return NS(dish=NS(**{**values, **changes}))


USER = NS(city="Pune", diet="veg", allergens=["peanut"])


def test_checkout_accepts_a_safe_cart() -> None:
    check_checkout(USER, [item()], enforce_hours=False)


@pytest.mark.parametrize(
    "items, code",
    [
        ([], "EMPTY_CART"),
        ([item(), item(restaurant_id="R2")], "CART_RESTAURANT_CONFLICT"),
        ([item(), item(allergens=["peanut"])], "ALLERGEN_BLOCKED"),
        ([item(veg_type="egg")], "DIET_BLOCKED"),
        (
            [item(restaurant=NS(name="X", city="Pune", is_open=False, open_hours=None))],
            "RESTAURANT_CLOSED",
        ),
        (
            [item(restaurant=NS(name="X", city="Delhi", is_open=True, open_hours=None))],
            "OUT_OF_DELIVERY_AREA",
        ),
    ],
)
def test_checkout_blocks(items: list, code: str) -> None:
    assert code_of(lambda: check_checkout(USER, items, enforce_hours=False)) == code


@pytest.mark.parametrize(
    "seconds, expected",
    [
        (0, []),
        (29, []),
        (30, ["ACCEPTED"]),
        (95, ["ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY"]),
        (10_000, ["ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]),
    ],
)
def test_status_follows_time(seconds: int, expected: list[str]) -> None:
    steps = pending_transitions("PLACED", NOW, NOW + timedelta(seconds=seconds), 30)
    assert [status for status, _ in steps] == expected


def test_status_never_goes_back_and_cancelled_is_final() -> None:
    later = NOW + timedelta(seconds=40)
    assert pending_transitions("PREPARING", NOW, later, 30) == []
    assert pending_transitions("CANCELLED", NOW, later, 30) == []
    assert can_cancel("PLACED") and can_cancel("ACCEPTED")
    assert not any(map(can_cancel, ("PREPARING", "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED")))