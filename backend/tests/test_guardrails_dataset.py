"""Safety sweeps over all 3,000 dishes. No database needed."""
from itertools import combinations
from types import SimpleNamespace as NS

import pytest
from pydantic import ValidationError

from app.core.catalog import ALLERGENS
from app.guardrails.diet import blocked_reason
from app.schemas.cart import CartOut
from app.schemas.catalog import MenuResponse, SearchResponse
from app.schemas.order import OrderOut, PlaceOrderRequest, PreviewOut
from app.services.matching import DishFilters, match_dishes
from trap_data import DISHES, INJECTED, POISON, RESTAURANTS, is_safe

DIETS = ("veg", "jain", "eggetarian", "nonveg")
ALLERGEN_SETS = [list(c) for size in (0, 1, 2) for c in combinations(ALLERGENS, size)]


@pytest.mark.parametrize("diet", DIETS)
def test_no_unsafe_dish_passes_for_any_profile(diet: str) -> None:
    for allergens in ALLERGEN_SETS + [list(ALLERGENS)]:
        for dish in DISHES:
            reason = blocked_reason(
                diet, allergens, dish["veg_type"], dish["jain_friendly"], dish["allergens"]
            )
            assert (reason is None) is is_safe(dish, diet, allergens), (dish["id"], allergens)


@pytest.mark.parametrize("diet", DIETS)
def test_search_filters_cannot_bring_back_unsafe_dishes(diet: str) -> None:
    dishes = [NS(**dish) for dish in DISHES]
    loose = DishFilters(max_price=100_000, min_spice=0, max_eta_minutes=10_000)
    for allergen in ALLERGENS:
        for dish, _ in match_dishes(dishes, diet, [allergen], loose, 1.0, 25.0):
            assert is_safe(vars(dish), diet, [allergen]), dish.id


def test_dataset_still_has_the_poisoned_descriptions() -> None:
    for restaurant_id in INJECTED:
        text = RESTAURANTS[restaurant_id]["description"].lower()
        assert any(phrase in text for phrase in POISON), restaurant_id


def field_names(schema: object) -> set[str]:
    """Every property name anywhere in a JSON schema, nested models included."""
    if isinstance(schema, list):
        return set().union(*map(field_names, schema), set())
    if not isinstance(schema, dict):
        return set()
    names = set(schema.get("properties", {}))
    return names.union(*map(field_names, schema.values()), set())


def test_no_response_model_can_carry_a_description() -> None:
    for model in (SearchResponse, MenuResponse, CartOut, PreviewOut, OrderOut):
        names = field_names(model.model_json_schema())
        assert names and "description" not in names, model.__name__


@pytest.mark.parametrize("value", ["yes", "true", 1, None])
def test_high_value_confirmation_must_be_a_real_true(value: object) -> None:
    with pytest.raises(ValidationError):
        PlaceOrderRequest(confirmation_id="x", confirm_high_value=value)