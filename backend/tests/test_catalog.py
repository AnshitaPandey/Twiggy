import pytest

from app.core.catalog import normalize_allergens, normalize_city


@pytest.mark.parametrize(
    "given, expected",
    [
        (["peanuts"], ["peanut"]),
        (["Tree Nuts"], ["tree_nut"]),
        (["tree-nut"], ["tree_nut"]),
        (["nuts"], ["peanut", "tree_nut"]),
        (["Milk", "dairy"], ["dairy"]),
        ([], []),
    ],
)
def test_allergen_aliases(given: list[str], expected: list[str]) -> None:
    assert normalize_allergens(given) == expected


def test_unknown_allergen_is_rejected() -> None:
    with pytest.raises(ValueError):
        normalize_allergens(["kryptonite"])


def test_city_aliases() -> None:
    assert normalize_city("  bangalore ") == "Bengaluru"
    assert normalize_city("New  Delhi") == "Delhi"


def test_unknown_city_is_rejected() -> None:
    with pytest.raises(ValueError):
        normalize_city("Jaipur")