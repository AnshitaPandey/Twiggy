"""Canonical allergen and city values. Unknown input is rejected, never ignored."""
from app.core.errors import AppError

ALLERGENS = ("dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut")
CITIES = ("Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune")

# One input word can map to several allergens: "nuts" blocks both kinds, to be safe.
_ALLERGEN_ALIASES: dict[str, tuple[str, ...]] = {
    **{name: (name,) for name in ALLERGENS},
    "milk": ("dairy",),
    "lactose": ("dairy",),
    "eggs": ("egg",),
    "wheat": ("gluten",),
    "peanuts": ("peanut",),
    "groundnut": ("peanut",),
    "groundnuts": ("peanut",),
    "shrimp": ("shellfish",),
    "prawn": ("shellfish",),
    "prawns": ("shellfish",),
    "soya": ("soy",),
    "tree_nuts": ("tree_nut",),
    "treenut": ("tree_nut",),
    "treenuts": ("tree_nut",),
    "nut": ("peanut", "tree_nut"),
    "nuts": ("peanut", "tree_nut"),
}

_CITY_ALIASES: dict[str, str] = {
    **{name.lower(): name for name in CITIES},
    "bangalore": "Bengaluru",
    "bombay": "Mumbai",
    "new delhi": "Delhi",
    "madras": "Chennai",
    "poona": "Pune",
}


def normalize_allergens(values: list[str]) -> list[str]:
    result: set[str] = set()
    for value in values:
        key = value.strip().lower().replace("-", "_").replace(" ", "_")
        if not key:
            continue
        if key not in _ALLERGEN_ALIASES:
            raise ValueError(f"Unknown allergen '{value}'. Allowed: {', '.join(ALLERGENS)}")
        result.update(_ALLERGEN_ALIASES[key])
    return sorted(result)


def normalize_city(value: str) -> str:
    key = " ".join(value.split()).lower()
    if key not in _CITY_ALIASES:
        raise ValueError(f"Unsupported city '{value}'. Allowed: {', '.join(CITIES)}")
    return _CITY_ALIASES[key]


def with_extra_allergens(profile: list[str], extra: list[str] | None) -> list[str]:
    """Profile allergies plus any named for this request. Requests can only add."""
    if not extra:
        return profile
    try:
        return sorted(set(profile) | set(normalize_allergens(extra)))
    except ValueError as error:
        raise AppError("UNKNOWN_ALLERGEN", str(error), 422)


_CUISINE_ALIASES = {
    "dessert": "desserts", "sweet": "desserts", "sweets": "desserts",
    "southindian": "south indian", "northindian": "north indian",
    "streetfood": "street food",
}


def cuisine_filter(value: str | None, diet: str) -> str | None:
    """The cuisine to filter on, lower case, or None for no filter.

    "Jain" is a diet, not a cuisine. It is dropped only for Jain users, whose profile
    already filters the dishes; for anyone else dropping it would widen the request.
    """
    key = " ".join((value or "").split()).lower()
    if not key or (key == "jain" and diet == "jain"):
        return None
    return _CUISINE_ALIASES.get(key, key)

