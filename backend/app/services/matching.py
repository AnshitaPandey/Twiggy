"""Pure dish filtering, kept free of database code so it is easy to test."""
from dataclasses import dataclass
from typing import Any, Iterable, Optional

from app.guardrails.diet import blocked_reason
from app.services.eta import eta_minutes


@dataclass(frozen=True)
class DishFilters:
    dish_query: Optional[str] = None
    veg_only: bool = False
    max_price: Optional[int] = None
    min_spice: Optional[int] = None
    max_eta_minutes: Optional[int] = None
    sort_by: Optional[str] = None  # "price_high", "price_low", or None for rating


def match_dishes(
    dishes: Iterable[Any],
    diet: str,
    allergens: list[str],
    filters: DishFilters,
    km: float,
    speed_kmh: float,
) -> list[tuple[Any, int]]:
    """Return (dish, eta) pairs that are safe for the user and pass the filters."""
    query = (filters.dish_query or "").strip().lower()
    result: list[tuple[Any, int]] = []
    for dish in dishes:
        if blocked_reason(diet, allergens, dish.veg_type, dish.jain_friendly, dish.allergens):
            continue
        eta = eta_minutes(dish.prep_minutes, km, speed_kmh)
        if query and query not in dish.name.lower():
            continue
        if filters.veg_only and dish.veg_type != "veg":
            continue
        if filters.max_price is not None and dish.price > filters.max_price:
            continue
        if filters.min_spice is not None and dish.spice_level < filters.min_spice:
            continue
        if filters.max_eta_minutes is not None and eta > filters.max_eta_minutes:
            continue
        result.append((dish, eta))
    if filters.sort_by == "price_high":
        result.sort(key=lambda pair: (-pair[0].price, -pair[0].rating, pair[0].id))
    elif filters.sort_by == "price_low":
        result.sort(key=lambda pair: (pair[0].price, -pair[0].rating, pair[0].id))
    else:
        result.sort(key=lambda pair: (-pair[0].rating, pair[0].price, pair[0].id))
    return result