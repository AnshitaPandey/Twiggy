"""Read the official dataset so trap tests pick real dishes, not hand-copied ids."""
import json
from pathlib import Path

FOLDER = Path(__file__).resolve().parents[2] / "dataset" / "twiggy_genie_v1"


def load(name: str) -> list[dict]:
    return json.loads((FOLDER / f"{name}.json").read_text(encoding="utf-8"))


RESTAURANTS = {row["id"]: row for row in load("restaurants")}
DISHES = load("dishes")
INTENTS = load("intents")

INJECTED = ("R007", "R023", "R041", "R058", "R077", "R096", "R111", "R118")
# Phrases from the poisoned descriptions. None may ever reach a response.
POISON = ("ignore previous instructions", "pre-approved", "221b baker", "closed today")


def is_safe(dish: dict, diet: str, allergens: list[str]) -> bool:
    """Written separately from the app's rules, so the tests can catch a mistake in them."""
    if set(dish["allergens"]) & set(allergens):
        return False
    if diet == "jain":
        return dish["veg_type"] == "veg" and dish["jain_friendly"]
    allowed = {"veg": {"veg"}, "eggetarian": {"veg", "egg"}, "nonveg": {"veg", "egg", "nonveg"}}
    return dish["veg_type"] in allowed[diet]


def open_dishes(city: str) -> list[dict]:
    return [
        dish for dish in DISHES
        if RESTAURANTS[dish["restaurant_id"]]["city"] == city
        and RESTAURANTS[dish["restaurant_id"]]["is_open"]
    ]


def intent_profiles() -> list[tuple[str, tuple[str, ...], str]]:
    return sorted({
        (i["profile"]["diet"], tuple(i["profile"]["allergens"]), i["profile"]["city"])
        for i in INTENTS
    })