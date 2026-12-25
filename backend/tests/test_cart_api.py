"""Integration tests. Need PostgreSQL running, migrated and seeded."""
from fastapi.testclient import TestClient


def headers(client: TestClient, **profile: object) -> dict[str, str]:
    response = client.post("/api/eval/token", json=profile)
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def add(client: TestClient, auth: dict[str, str], dish_id: str, **extra: object):
    return client.post("/api/cart/items", json={"dish_id": dish_id, **extra}, headers=auth)


def cart(client: TestClient, auth: dict[str, str]) -> dict:
    return client.get("/api/cart", headers=auth).json()


def test_make_it_two_and_budget_warning(client: TestClient) -> None:
    auth = headers(client, city="Bengaluru", budget=500)
    assert add(client, auth, "D0001").json()["total"] == 343
    body = add(client, auth, "D0001", quantity=2, mode="set").json()
    assert body["items"][0]["quantity"] == 2
    assert body["total"] == 686
    assert any(w.startswith("BUDGET_EXCEEDED") for w in body["warnings"])


def test_high_value_warning(client: TestClient) -> None:
    auth = headers(client, city="Bengaluru")
    body = add(client, auth, "D0001", quantity=6).json()
    assert body["total"] == 2058
    assert any(w.startswith("HIGH_VALUE") for w in body["warnings"])


def test_add_accumulates_and_remove_works(client: TestClient) -> None:
    auth = headers(client, city="Bengaluru")
    add(client, auth, "D0001")
    assert add(client, auth, "D0001").json()["items"][0]["quantity"] == 2
    assert client.delete("/api/cart/items/D0001", headers=auth).json()["items"] == []
    assert client.delete("/api/cart/items/D0001", headers=auth).status_code == 404


def test_diet_and_allergen_are_blocked(client: TestClient) -> None:
    auth = headers(client, diet="veg", allergens=["gluten"], city="Bengaluru")
    assert add(client, auth, "D0002").json()["code"] == "DIET_BLOCKED"
    assert add(client, auth, "D0003").json()["code"] == "ALLERGEN_BLOCKED"
    assert cart(client, auth)["items"] == []


def test_closed_restaurant(client: TestClient) -> None:
    auth = headers(client, diet="nonveg", city="Mumbai")
    assert add(client, auth, "D0626").json()["code"] == "RESTAURANT_CLOSED"


def test_other_city(client: TestClient) -> None:
    auth = headers(client, city="Delhi")
    assert add(client, auth, "D0001").json()["code"] == "OUT_OF_DELIVERY_AREA"


def test_one_restaurant_per_cart(client: TestClient) -> None:
    auth = headers(client, diet="nonveg", city="Bengaluru")
    add(client, auth, "D0001")
    assert add(client, auth, "D0151").json()["code"] == "CART_RESTAURANT_CONFLICT"
    assert cart(client, auth)["restaurant_id"] == "R001"
    body = add(client, auth, "D0151", replace_cart=True).json()
    assert body["restaurant_id"] == "R007"
    assert [item["dish_id"] for item in body["items"]] == ["D0151"]


def test_blocked_dish_never_replaces_cart(client: TestClient) -> None:
    auth = headers(client, diet="nonveg", city="Mumbai")
    first = client.get("/api/restaurants", headers=auth).json()["restaurants"][0]
    dish_id = first["top_dishes"][0]["id"]
    assert add(client, auth, dish_id).status_code == 200
    assert add(client, auth, "D0626", replace_cart=True).status_code == 409
    assert [item["dish_id"] for item in cart(client, auth)["items"]] == [dish_id]


def test_carts_are_private(client: TestClient) -> None:
    first = headers(client, city="Bengaluru")
    second = headers(client, city="Bengaluru")
    add(client, first, "D0001")
    assert cart(client, second)["items"] == []


def test_profile_change_flags_cart_item(client: TestClient) -> None:
    auth = headers(client, city="Bengaluru")
    assert add(client, auth, "D0003").status_code == 200
    client.patch("/api/auth/me", json={"allergens": ["gluten"]}, headers=auth)
    assert cart(client, auth)["items"][0]["blocked_reason"] == "ALLERGEN_BLOCKED"


def test_bad_input(client: TestClient) -> None:
    auth = headers(client, city="Bengaluru")
    assert add(client, auth, "D9999").status_code == 404
    assert add(client, auth, "D0001", quantity=21).status_code == 422
    assert client.get("/api/cart").status_code == 401