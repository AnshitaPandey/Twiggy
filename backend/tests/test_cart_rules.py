import pytest

from app.core.errors import AppError
from app.guardrails.budget import budget_warnings
from app.services.cart_rules import new_quantity


def test_add_and_set() -> None:
    assert new_quantity(1, 2, "add") == 3
    assert new_quantity(5, 2, "set") == 2
    assert new_quantity(5, 0, "set") == 0


@pytest.mark.parametrize(
    "current, quantity, mode", [(0, 0, "add"), (0, -1, "set"), (19, 2, "add"), (0, 1, "swap")]
)
def test_bad_quantities(current: int, quantity: int, mode: str) -> None:
    with pytest.raises(AppError):
        new_quantity(current, quantity, mode)


def test_budget_warnings() -> None:
    assert budget_warnings(400, 500) == []
    assert len(budget_warnings(600, 500)) == 1
    assert len(budget_warnings(2001, 500)) == 2
    assert budget_warnings(2000, None) == []