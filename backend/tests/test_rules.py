from datetime import time

import pytest

from app.guardrails.availability import accepting_orders, within_hours
from app.guardrails.diet import blocked_reason, diet_allows
from app.services.eta import distance_km, eta_minutes


@pytest.mark.parametrize(
    "diet, veg_type, jain, allowed",
    [
        ("veg", "veg", False, True),
        ("veg", "egg", False, False),
        ("eggetarian", "egg", False, True),
        ("eggetarian", "nonveg", False, False),
        ("jain", "veg", False, False),
        ("jain", "veg", True, True),
        ("nonveg", "nonveg", False, True),
        ("mystery", "veg", True, False),
    ],
)
def test_diet_matrix(diet: str, veg_type: str, jain: bool, allowed: bool) -> None:
    assert diet_allows(diet, veg_type, jain) is allowed


def test_allergen_blocks_even_with_old_spelling() -> None:
    assert blocked_reason("veg", ["peanuts"], "veg", False, ["peanut"]) == "ALLERGEN_BLOCKED"


def test_unreadable_allergen_data_blocks() -> None:
    assert blocked_reason("veg", [], "veg", False, None) == "ALLERGEN_BLOCKED"
    assert blocked_reason("veg", ["???"], "veg", False, []) == "ALLERGEN_BLOCKED"


def test_eta_adds_prep_and_travel() -> None:
    assert distance_km(12.0, 77.0, 12.0, 77.0) == 0
    assert eta_minutes(15, 5.0, 25.0) == 27


def test_hours_past_midnight() -> None:
    assert within_hours("18:00-02:00", time(1, 0))
    assert not within_hours("18:00-02:00", time(12, 0))


def test_closed_flag_always_wins() -> None:
    assert not accepting_orders(False, "00:00-23:59", enforce_hours=False)