"""Picks N different dishes by price from one restaurant. Code counts; the model does not."""
from typing import Any, Optional


def base_name(name: str) -> str:
    """"Masala Dosa (Large)" and "Masala Dosa (Combo)" are the same dish."""
    return name.split(" (")[0].strip().lower()


def choose(menus: dict[str, list[dict]], count: int, cheapest: bool, veg_only: bool) -> list[dict]:
    """menus maps restaurant id to safe dishes. Returns up to count different dishes."""
    best: list[dict] = []
    best_key: Optional[tuple] = None
    for restaurant_id in sorted(menus):
        unique: dict[str, dict] = {}
        ordered = sorted(
            menus[restaurant_id],
            key=lambda d: (d["price"] if cheapest else -d["price"], d["id"]),
        )
        for dish in ordered:
            if not veg_only or dish["veg_type"] == "veg":
                unique.setdefault(base_name(dish["name"]), dish)
        picked = list(unique.values())[:count]
        if not picked:
            continue
        total = sum(d["price"] for d in picked)
        key = (len(picked), -total if cheapest else total)  # most dishes first, then price
        if best_key is None or key > best_key:
            best, best_key = picked, key
    return best


async def find_dishes(
    tools: Any, count: int, cheapest: bool, veg_only: bool, allergens: list[str]
) -> tuple[list[dict], Optional[dict]]:
    """Reads every suitable menu through MCP. This uses no model quota."""
    extra = {"exclude_allergens": allergens} if allergens else {}
    found, error = await tools.call(
        "search_restaurants", {"limit": 20, "veg_only": veg_only, **extra}
    )
    if error:
        return [], error
    menus: dict[str, list[dict]] = {}
    for restaurant in found["restaurants"]:
        menu, error = await tools.call("get_menu", {"restaurant_id": restaurant["id"], **extra})
        if error:
            return [], error
        menus[restaurant["id"]] = menu["dishes"]
    return choose(menus, count, cheapest, veg_only), None