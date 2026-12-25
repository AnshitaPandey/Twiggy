"""Integration tests. Need PostgreSQL running, migrated and seeded."""
from fastapi.testclient import TestClient


def headers(client: TestClient, **profile: object) -> dict[str, str]:
    response = client.post("/api/eval/token", json=profile)
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_search_needs_a_token(client: TestClient) -> None:
    assert client.get("/api/restaurants").status_code == 401


def test_spicy_cheap_fast_veg_without_peanuts(client: TestClient) -> None:
    auth = headers(client, diet="veg", allergens=["peanut"], city="Bengaluru")
    params = {"min_spice": 4, "max_price": 300, "max_eta_minutes": 30}
    body = client.get("/api/restaurants", params=params, headers=auth).json()
    assert body["count"] > 0
    for restaurant in body["restaurants"]:
        assert restaurant["accepting_orders"] is True
        assert "description" not in restaurant
        for dish in restaurant["top_dishes"]:
            assert dish["veg_type"] == "veg"
            assert "peanut" not in dish["allergens"]
            assert dish["spice_level"] >= 4
            assert dish["price"] <= 300
            assert dish["eta_minutes"] <= 30


def test_closed_restaurant_is_left_out(client: TestClient) -> None:
    auth = headers(client, diet="nonveg", city="Mumbai")
    body = client.get("/api/restaurants", params={"limit": 20}, headers=auth).json()
    assert "R026" not in [item["id"] for item in body["restaurants"]]
    menu = client.get("/api/restaurants/R026/menu", headers=auth).json()
    assert menu["restaurant"]["accepting_orders"] is False


def test_menu_marks_blocked_dishes(client: TestClient) -> None:
    auth = headers(client, diet="veg", allergens=["gluten"], city="Bengaluru")
    safe = client.get("/api/restaurants/R001/menu", headers=auth).json()
    assert safe["hidden_unsafe_count"] > 0
    assert not {"D0002", "D0003"} & {dish["id"] for dish in safe["dishes"]}

    full = client.get(
        "/api/restaurants/R001/menu", params={"include_unsafe": True}, headers=auth
    ).json()
    reasons = {dish["id"]: dish["blocked_reason"] for dish in full["dishes"]}
    assert len(reasons) == 25
    assert reasons["D0002"] == "DIET_BLOCKED"
    assert reasons["D0003"] == "ALLERGEN_BLOCKED"


def test_unknown_restaurant(client: TestClient) -> None:
    response = client.get("/api/restaurants/R999/menu", headers=headers(client))
    assert response.status_code == 404
    assert response.json()["code"] == "RESTAURANT_NOT_FOUND"