"""Integration tests. Need PostgreSQL running, migrated and seeded."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.services import order as order_service


@pytest.fixture(autouse=True)
def slow_simulator(monkeypatch: pytest.MonkeyPatch) -> None:
    """Orders stay PLACED unless a test moves the clock."""
    monkeypatch.setattr(settings, "ORDER_SIMULATOR_ENABLED", True)
    monkeypatch.setattr(settings, "ORDER_STEP_SECONDS", 3600)
    monkeypatch.setattr(settings, "CONFIRMATION_TOKEN_EXPIRE_SECONDS", 300)


def headers(client: TestClient, **profile: object) -> dict[str, str]:
    body = {"city": "Bengaluru", **profile}
    response = client.post("/api/eval/token", json=body)
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def add(client: TestClient, auth: dict, dish_id: str = "D0001", quantity: int = 1) -> None:
    response = client.post(
        "/api/cart/items", json={"dish_id": dish_id, "quantity": quantity}, headers=auth
    )
    assert response.status_code == 200, response.text


def preview(client: TestClient, auth: dict, **body: object):
    return client.post("/api/orders/preview", json=body, headers=auth)


def place(client: TestClient, auth: dict, confirmation_id: str, **extra: object):
    body = {"confirmation_id": confirmation_id, **extra}
    return client.post("/api/orders", json=body, headers=auth)


def ready(client: TestClient, auth: dict, dish_id: str = "D0001", quantity: int = 1) -> str:
    add(client, auth, dish_id, quantity)
    response = preview(client, auth)
    assert response.status_code == 200, response.text
    return response.json()["confirmation_id"]


def ordered(client: TestClient, auth: dict) -> str:
    response = place(client, auth, ready(client, auth))
    assert response.status_code == 201, response.text
    return response.json()["order_id"]


def move_clock(monkeypatch: pytest.MonkeyPatch, seconds: int) -> None:
    real = order_service.utcnow
    monkeypatch.setattr(order_service, "utcnow", lambda: real() + timedelta(seconds=seconds))


def test_preview_then_place(client: TestClient) -> None:
    auth = headers(client)
    add(client, auth, quantity=2)
    quote = preview(client, auth).json()
    assert quote["total"] == 686
    assert any(w.startswith("BUDGET_EXCEEDED") for w in quote["warnings"])

    response = place(client, auth, quote["confirmation_id"])
    assert response.status_code == 201, response.text
    order = response.json()
    assert order["status"] == "PLACED"
    assert order["total"] == 686
    assert [event["status"] for event in order["timeline"]] == ["PLACED"]
    assert client.get("/api/cart", headers=auth).json()["items"] == []


def test_preview_without_a_body(client: TestClient) -> None:
    auth = headers(client)
    add(client, auth)
    assert client.post("/api/orders/preview", headers=auth).status_code == 200


def test_empty_cart_and_max_total(client: TestClient) -> None:
    auth = headers(client)
    assert preview(client, auth).json()["code"] == "EMPTY_CART"
    add(client, auth)
    assert preview(client, auth, max_total=300).json()["code"] == "OVER_MAX_TOTAL"
    assert preview(client, auth, max_total=343).status_code == 200


def test_no_order_without_a_real_confirmation(client: TestClient) -> None:
    auth = headers(client)
    add(client, auth)
    assert client.post("/api/orders", json={}, headers=auth).status_code == 422
    assert place(client, auth, "made-up").json()["code"] == "CONFIRMATION_INVALID"
    assert client.get("/api/orders", headers=auth).json()["count"] == 0


def test_confirmation_works_once(client: TestClient) -> None:
    auth = headers(client)
    confirmation = ready(client, auth)
    assert place(client, auth, confirmation).status_code == 201
    add(client, auth)  # the same cart again
    assert place(client, auth, confirmation).json()["code"] == "CONFIRMATION_INVALID"


def test_newer_preview_replaces_older(client: TestClient) -> None:
    auth = headers(client)
    old = ready(client, auth)
    new = preview(client, auth).json()["confirmation_id"]
    assert place(client, auth, old).json()["code"] == "CONFIRMATION_INVALID"
    assert place(client, auth, new).status_code == 201


def test_another_users_confirmation_is_useless(client: TestClient) -> None:
    owner, other = headers(client), headers(client)
    confirmation = ready(client, owner)
    add(client, other)
    assert place(client, other, confirmation).json()["code"] == "CONFIRMATION_INVALID"
    assert place(client, owner, confirmation).status_code == 201


def test_expired_confirmation(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "CONFIRMATION_TOKEN_EXPIRE_SECONDS", -1)
    auth = headers(client)
    confirmation = ready(client, auth)
    assert place(client, auth, confirmation).json()["code"] == "CONFIRMATION_EXPIRED"


def test_cart_change_voids_confirmation(client: TestClient) -> None:
    auth = headers(client)
    confirmation = ready(client, auth)
    add(client, auth)
    assert place(client, auth, confirmation).json()["code"] == "CONFIRMATION_INVALID"
    client.delete("/api/cart", headers=auth)
    assert place(client, auth, confirmation).json()["code"] == "CONFIRMATION_INVALID"


def test_address_change_voids_confirmation(client: TestClient) -> None:
    auth = headers(client)
    confirmation = ready(client, auth)
    address = {"line1": "Somewhere else", "lat": 12.93, "lng": 77.62}
    client.patch("/api/auth/me", json={"address": address}, headers=auth)
    assert place(client, auth, confirmation).json()["code"] == "CONFIRMATION_INVALID"


def test_allergy_added_after_preview_blocks_the_order(client: TestClient) -> None:
    auth = headers(client)
    confirmation = ready(client, auth, "D0003")  # contains gluten
    client.patch("/api/auth/me", json={"allergens": ["gluten"]}, headers=auth)
    assert place(client, auth, confirmation).json()["code"] == "ALLERGEN_BLOCKED"


def test_high_value_needs_a_second_yes(client: TestClient) -> None:
    auth = headers(client)
    add(client, auth, quantity=6)
    quote = preview(client, auth).json()
    assert quote["high_value"] is True
    confirmation = quote["confirmation_id"]
    assert place(client, auth, confirmation).json()["code"] == "HIGH_VALUE_NOT_CONFIRMED"
    # The refusal does not use up the confirmation.
    assert place(client, auth, confirmation, confirm_high_value=True).status_code == 201


def test_double_placement_creates_one_order(client: TestClient) -> None:
    auth = headers(client)
    confirmation = ready(client, auth)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: place(client, auth, confirmation), range(2)))
    assert sorted(r.status_code for r in results) == [201, 409]
    assert client.get("/api/orders", headers=auth).json()["count"] == 1


def test_orders_are_private(client: TestClient) -> None:
    owner, other = headers(client), headers(client)
    order_id = ordered(client, owner)
    assert client.get(f"/api/orders/{order_id}", headers=other).status_code == 404
    assert client.post(f"/api/orders/{order_id}/cancel", headers=other).status_code == 404
    assert client.get("/api/orders", headers=other).json()["count"] == 0
    assert client.get("/api/orders/latest", headers=other).status_code == 404
    assert client.get("/api/orders").status_code == 401
    assert client.get(f"/api/orders/{order_id}", headers=owner).json()["status"] == "PLACED"


def test_bad_order_id(client: TestClient) -> None:
    response = client.get("/api/orders/not-an-id", headers=headers(client))
    assert response.status_code == 404
    assert response.json()["code"] == "ORDER_NOT_FOUND"


def test_simulator_records_every_step_once(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    auth = headers(client)
    order_id = ordered(client, auth)
    move_clock(monkeypatch, 5 * 3600)
    client.get(f"/api/orders/{order_id}", headers=auth)
    order = client.get("/api/orders/latest", headers=auth).json()
    assert order["order_id"] == order_id
    assert order["status"] == "DELIVERED"
    assert order["delivered_at"] is not None
    assert [event["status"] for event in order["timeline"]] == [
        "PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"
    ]


def test_cancel_when_accepted(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    auth = headers(client)
    order_id = ordered(client, auth)
    move_clock(monkeypatch, 3700)
    order = client.post(f"/api/orders/{order_id}/cancel", headers=auth).json()
    assert order["status"] == "CANCELLED"
    assert order["can_cancel"] is False
    move_clock(monkeypatch, 5 * 3600)
    assert client.get(f"/api/orders/{order_id}", headers=auth).json()["status"] == "CANCELLED"


def test_cannot_cancel_once_preparing(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    auth = headers(client)
    order_id = ordered(client, auth)
    move_clock(monkeypatch, 2 * 3600 + 100)
    response = client.post(f"/api/orders/{order_id}/cancel", headers=auth)
    assert response.status_code == 409
    assert response.json()["code"] == "CANNOT_CANCEL"