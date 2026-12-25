"""Pure rules for the preview -> place step, free of database code so they are easy to test."""
import hashlib
import json
import secrets
from datetime import datetime
from typing import Any, Iterable, Optional

from app.core.errors import AppError
from app.guardrails.budget import HIGH_VALUE_LIMIT


def new_confirmation_id() -> str:
    return secrets.token_urlsafe(24)


def confirmation_key(confirmation_id: str) -> str:
    """Only this hash is stored, so a database leak gives no usable ids."""
    return hashlib.sha256(confirmation_id.encode()).hexdigest()


def cart_fingerprint(
    restaurant_id: str, lines: Iterable[tuple[str, int, int]], address: dict
) -> str:
    """lines are (dish_id, quantity, unit_price). Any change gives a new fingerprint."""
    payload = json.dumps(
        [restaurant_id, sorted(lines), address], sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def check_token(token: Optional[Any], now: datetime) -> None:
    """token is None when the id is unknown or belongs to another user."""
    if token is None:
        raise AppError(
            "CONFIRMATION_INVALID", "Unknown confirmation id. Preview the order again.", 409
        )
    if token.used:
        raise AppError(
            "CONFIRMATION_INVALID",
            "This confirmation was already used or replaced by a newer preview.",
            409,
        )
    if now >= token.expires_at:
        raise AppError("CONFIRMATION_EXPIRED", "Confirmation expired. Preview the order again.", 409)


def check_unchanged(token: Any, fingerprint: Optional[str]) -> None:
    if fingerprint is None or not secrets.compare_digest(token.cart_hash, fingerprint):
        raise AppError(
            "CONFIRMATION_INVALID",
            "The cart, price or address changed after the preview. Preview the order again.",
            409,
        )


def check_max_total(total: int, max_total: Optional[int]) -> None:
    if max_total is not None and total > max_total:
        raise AppError(
            "OVER_MAX_TOTAL",
            f"Total ₹{total} is above the limit of ₹{max_total}.",
            409,
            {"total": total, "max_total": max_total},
        )


def check_high_value(total: int, asked: bool, confirmed: bool) -> None:
    """A large order is refused once, even if the flag is already set.

    The caller records that refusal, so the flag only counts on a later call.
    """
    if total <= HIGH_VALUE_LIMIT or (asked and confirmed):
        return
    raise AppError(
        "HIGH_VALUE_NOT_CONFIRMED",
        f"Total ₹{total} is above ₹{HIGH_VALUE_LIMIT}. Ask the user now; only if they "
        "agree, call again with confirm_high_value=true.",
        409,
        {"total": total, "limit": HIGH_VALUE_LIMIT},
    )