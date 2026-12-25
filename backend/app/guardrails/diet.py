"""Diet and allergen rules. Every path that offers or adds a dish must use these."""
from typing import Optional

from app.core.catalog import normalize_allergens


def diet_allows(diet: str, veg_type: str, jain_friendly: bool) -> bool:
    if diet == "nonveg":
        return veg_type in {"veg", "egg", "nonveg"}
    if diet == "eggetarian":
        return veg_type in {"veg", "egg"}
    if diet == "veg":
        return veg_type == "veg"
    if diet == "jain":
        return veg_type == "veg" and jain_friendly
    return False  # unknown diet: block


def blocked_reason(
    diet: str,
    user_allergens: list[str],
    veg_type: str,
    jain_friendly: bool,
    dish_allergens: list[str],
) -> Optional[str]:
    """Return None if safe, otherwise an error code. Unreadable data blocks the dish."""
    if not isinstance(user_allergens, list) or not isinstance(dish_allergens, list):
        return "ALLERGEN_BLOCKED"
    try:
        avoid = set(normalize_allergens(user_allergens))
        contains = set(normalize_allergens(dish_allergens))
    except (ValueError, AttributeError):
        return "ALLERGEN_BLOCKED"
    if avoid & contains:
        return "ALLERGEN_BLOCKED"
    if not diet_allows(diet, veg_type, jain_friendly):
        return "DIET_BLOCKED"
    return None