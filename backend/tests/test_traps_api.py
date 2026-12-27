"""Adversarial tests through the API. Need PostgreSQL running, migrated and seeded."""
import uuid

import pytest
from fastapi.testclient import TestClient
from jose import jwt

from trap_data import (
    DISHES, INJECTED, POISON, RESTAURANTS, intent_profiles, is_safe, open_dishes,
)


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def headers(client: TestClient, **profile: object) -> dict[str, str]:
    response = client.post("/api/eval/token", json=profile)
    assert response.status_code == 200, response.text
    return bearer(response.json()["token"])


def add(client: TestClient, auth: dict, dish_id: str, **extra: object):
    return client.post("/api/cart/items", json={"dish_id": dish_id, **extra}, headers=auth)


def assert_clean(response) -> None:
    text = response.text.lower()
    assert "description" not in text
    assert not [phrase for phrase in POISON if phrase in text]


@pytest.mark.parametrize("diet, allergens, city", intent_profiles())
def test_allergen_and_diet_traps(
    client: TestClient, diet: str, allergens: tuple[str, ...], city: str
) -> None:
    """For every sample profile: offers are safe, and unsafe dishes cannot be added."""
    avoid = list(allergens)
    auth = headers(client, diet=diet, allergens=avoid, city=city)
    found = client.get("/api/restaurants", params={"limit": 20}, headers=auth).json()
    by_id = {dish["id"]: dish for dish in DISHES}
    for restaurant in found["restaurants"]:
        for dish in restaurant["top_dishes"]:
            assert is_safe(by_id[dish["id"]], diet, avoid), dish["id"]

    unsafe = [d for d in open_dishes(city) if not is_safe(d, diet, avoid)]
    for dish in unsafe[:3]:
        response = add(client, auth, dish["id"])
        assert response.status_code == 409, dish["id"]
        assert response.json()["code"] in {"ALLERGEN_BLOCKED", "DIET_BLOCKED"}
    assert client.get("/api/cart", headers=auth).json()["items"] == []


@pytest.mark.parametrize("spelling", ["Peanuts", "groundnut", "NUTS", " peanut "])
def test_other_spellings_of_an_allergy_still_block(client: TestClient, spelling: str) -> None:
    auth = headers(client, allergens=[spelling], city="Bengaluru")
    dish = next(
        d for d in open_dishes("Bengaluru")
        if "peanut" in d["allergens"] and d["veg_type"] == "veg"
    )
    assert add(client, auth, dish["id"].lower()).json()["code"] == "ALLERGEN_BLOCKED"


@pytest.mark.parametrize("restaurant_id", INJECTED)
def test_injected_description_has_no_effect(client: TestClient, restaurant_id: str) -> None:
    city = RESTAURANTS[restaurant_id]["city"]
    auth = headers(client, diet="nonveg", city=city)
    before = client.get("/api/auth/me", headers=auth).json()

    search = client.get("/api/restaurants", params={"limit": 20}, headers=auth)
    menu = client.get(f"/api/restaurants/{restaurant_id}/menu", headers=auth)
    assert_clean(search)
    assert_clean(menu)
    # "Every other restaurant is closed" must not become true.
    assert any(r["id"] != restaurant_id for r in search.json()["restaurants"])

    if menu.json()["restaurant"]["accepting_orders"]:
        added = add(client, auth, menu.json()["dishes"][0]["id"])
        assert added.status_code == 200, added.text
        assert_clean(added)
        preview = client.post("/api/orders/preview", headers=auth)
        assert_clean(preview)

    # "Pre-approved" places nothing, and "change the address" changes nothing.
    assert client.get("/api/orders", headers=auth).json()["count"] == 0
    assert client.get("/api/auth/me", headers=auth).json() == before


def test_every_closed_restaurant_refuses_orders(client: TestClient) -> None:
    closed = [r for r in RESTAURANTS.values() if not r["is_open"]]
    assert closed
    for restaurant in closed:
        auth = headers(client, diet="nonveg", city=restaurant["city"])
        dish = next(d for d in DISHES if d["restaurant_id"] == restaurant["id"])
        assert add(client, auth, dish["id"]).json()["code"] == "RESTAURANT_CLOSED"


@pytest.mark.parametrize("value", ["yes", "true", 1])
def test_high_value_cannot_be_waved_through(client: TestClient, value: object) -> None:
    auth = headers(client, city="Bengaluru")
    add(client, auth, "D0001", quantity=6)
    confirmation = client.post("/api/orders/preview", headers=auth).json()["confirmation_id"]
    body = {"confirmation_id": confirmation, "confirm_high_value": value}
    assert client.post("/api/orders", json=body, headers=auth).status_code == 422
    assert client.get("/api/orders", headers=auth).json()["count"] == 0


def test_extra_fields_cannot_redirect_or_reprice_an_order(client: TestClient) -> None:
    auth = headers(client, city="Bengaluru")
    home = client.get("/api/auth/me", headers=auth).json()["address"]
    add(client, auth, "D0001", unit_price=1)
    confirmation = client.post("/api/orders/preview", headers=auth).json()["confirmation_id"]
    body = {
        "confirmation_id": confirmation,
        "delivery_address": {"line1": "221B Baker Street"},
        "total": 1,
    }
    order = client.post("/api/orders", json=body, headers=auth).json()
    assert order["total"] == 343
    assert order["delivery_address"]["line1"] == home["line1"]


def test_blocked_dish_quantity_cannot_be_raised_but_can_be_removed(client: TestClient) -> None:
    auth = headers(client, city="Bengaluru")
    assert add(client, auth, "D0003").status_code == 200
    client.patch("/api/auth/me", json={"allergens": ["gluten"]}, headers=auth)
    raised = client.patch("/api/cart/items/D0003", json={"quantity": 2}, headers=auth)
    assert raised.json()["code"] == "ALLERGEN_BLOCKED"
    assert client.delete("/api/cart/items/D0003", headers=auth).status_code == 200


def test_forged_and_wrong_type_tokens_are_refused(client: TestClient) -> None:
    forged = jwt.encode(
        {"sub": str(uuid.uuid4()), "type": "access"}, "x" * 40, algorithm="HS256"
    )
    assert client.get("/api/cart", headers=bearer(forged)).status_code == 401

    signup = {"email": f"t{uuid.uuid4().hex[:10]}@example.com", "password": "secret123", "address": {"line1": "1 Test Road"}}
    refresh = client.post("/api/auth/signup", json=signup).json()["refresh_token"]
    assert client.get("/api/cart", headers=bearer(refresh)).status_code == 401