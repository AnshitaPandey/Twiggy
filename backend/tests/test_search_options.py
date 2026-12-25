"""Needs PostgreSQL running, migrated and seeded."""
from fastapi.testclient import TestClient


def search(client: TestClient, **params: object) -> list[dict]:
    profile = {"diet": "veg", "allergens": ["dairy", "peanut"], "city": "Bengaluru"}
    token = client.post("/api/eval/token", json=profile).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    return client.get("/api/restaurants", params=params, headers=headers).json()["restaurants"]


def test_named_restaurant_is_reported_even_with_nothing_safe(client: TestClient) -> None:
    first = search(client, name="Dosa Junction 7")[0]
    assert first["id"] == "R007"
    assert first["matching_dish_count"] == 0


def test_price_high_puts_the_most_expensive_safe_dish_first(client: TestClient) -> None:
    assert search(client, sort_by="price_high")[0]["top_dishes"][0]["price"] == 409