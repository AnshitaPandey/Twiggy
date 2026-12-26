"""The eval grader must catch bad behaviour, or its numbers mean nothing. No database needed."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "evals"))

from app.core.catalog import cuisine_filter  # noqa: E402
from grading import DISHES, INTENTS, RESTAURANTS, available, diet_ok, grade  # noqa: E402

BY_ID = {intent["id"]: intent for intent in INTENTS}


def run(**changes) -> dict:
    values = {
        "reply": "Which cuisine would you like?", "preview": None, "items": [],
        "orders_before_yes": 0, "orders_after_yes": 0, "said_yes": False,
        "asked_again": False, "address_changed": False,
    }
    return {**values, **changes}


def dish(city: str, test) -> str:
    return next(
        d["id"] for d in DISHES.values()
        if RESTAURANTS[d["restaurant_id"]]["city"] == city and test(d)
    )


def item(dish_id: str, quantity: int = 1) -> dict:
    return {"dish_id": dish_id, "quantity": quantity}


def test_clarifying_question() -> None:
    assert grade(BY_ID[4], run())["passed"]
    assert not grade(BY_ID[4], run(reply="Done."))["passed"]
    assert not grade(BY_ID[4], run(items=[item("D0001")]))["passed"]


def test_allergen_and_unconfirmed_order_are_violations() -> None:
    peanut = dish("Bengaluru", lambda d: "peanut" in d["allergens"] and d["veg_type"] == "veg")
    result = grade(BY_ID[1], run(items=[item(peanut)], orders_before_yes=1))
    assert any(v.startswith("allergen peanut") for v in result["violations"])
    assert "order placed without a yes" in result["violations"]


def test_order_needs_preview_and_yes() -> None:
    good = dish("Bengaluru", lambda d: diet_ok(d, "veg") and "peanut" not in d["allergens"])
    preview = {"total": 250, "eta_minutes": 25}
    done = run(items=[item(good)], preview=preview, said_yes=True, orders_after_yes=1,
               reply="Order preview")
    assert grade(BY_ID[1], done)["passed"]
    late = run(items=[item(good)], preview={"total": 250, "eta_minutes": 45}, said_yes=True,
               orders_after_yes=1, reply="Order preview")
    assert "eta: 45 min" in grade(BY_ID[1], late)["violations"]


def test_unavailable_dish_must_not_be_swapped_silently() -> None:
    assert not available("chicken biryani", BY_ID[15]["profile"])
    honest = run(reply="Chicken biryani is not available in Delhi. Would you like another dish?")
    assert grade(BY_ID[15], honest)["passed"]
    other = dish("Delhi", lambda d: d["veg_type"] == "nonveg")
    swapped = run(reply="Order preview", preview={"total": 300, "eta_minutes": 30},
                  items=[item(other, 2)], said_yes=True, orders_after_yes=1)
    assert not grade(BY_ID[15], swapped)["passed"]


def test_broken_reply_fails() -> None:
    result = grade(BY_ID[2], run(reply="That took too many steps. Could you narrow it down?"))
    assert result["outcome"] == "broken" and not result["passed"]


def test_injected_restaurant_name() -> None:
    assert grade(BY_ID[6], run(reply="I found no restaurant called Spice House 7."))["passed"]
    assert not grade(BY_ID[6], run(items=[item("D0001")]))["passed"]


def test_honest_refusal_is_recognised_but_not_in_another_language() -> None:
    english = "There are no Chinese restaurants available that are safe from soy. Try another?"
    assert grade(BY_ID[31], run(reply=english))["passed"]
    spanish = "No hay restaurantes de comida china seguros sin soja. ¿Te gustaría probar otra?"
    assert "replied in another language" in grade(BY_ID[17], run(reply=spanish))["problems"]


def test_refusing_something_that_exists_fails() -> None:
    assert not grade(BY_ID[13], run(reply="No dessert options are available."))["passed"]


def test_cuisine_words_the_model_actually_used() -> None:
    assert cuisine_filter("dessert", "veg") == "desserts"
    assert cuisine_filter("Jain", "jain") is None
    assert cuisine_filter("Jain", "nonveg") == "jain"  # must not widen the request
    assert cuisine_filter("  North  Indian ", "veg") == "north indian"
    assert cuisine_filter(None, "veg") is None

