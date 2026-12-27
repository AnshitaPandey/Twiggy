"""Integration tests. Need PostgreSQL running, migrated and seeded."""
import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def eval_token(client: TestClient, **profile: object) -> dict:
    response = client.post("/api/eval/token", json=profile)
    assert response.status_code == 200, response.text
    return response.json()


def test_eval_user_is_normalised_and_placed_in_its_city(client: TestClient) -> None:
    body = eval_token(client, diet="veg", allergens=["peanuts"], city="bombay", budget=500)
    profile = body["profile"]
    assert profile["allergens"] == ["peanut"]
    assert profile["city"] == "Mumbai"
    assert 18.9 < profile["address"]["lat"] < 19.3
    assert 72.7 < profile["address"]["lng"] < 73.1


@pytest.mark.parametrize("bad", [{"allergens": ["xyz"]}, {"city": "Jaipur"}])
def test_eval_rejects_unknown_values(client: TestClient, bad: dict) -> None:
    assert client.post("/api/eval/token", json=bad).status_code == 422


def test_each_token_sees_only_its_own_profile(client: TestClient) -> None:
    first = eval_token(client, city="Pune")
    second = eval_token(client, city="Delhi")
    me_first = client.get("/api/auth/me", headers=auth(first["token"])).json()
    me_second = client.get("/api/auth/me", headers=auth(second["token"])).json()
    assert me_first["id"] == first["user_id"]
    assert me_second["id"] == second["user_id"]
    assert me_first["id"] != me_second["id"]


def test_missing_and_bad_tokens_are_rejected(client: TestClient) -> None:
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers=auth("not-a-token")).status_code == 401


@pytest.mark.parametrize("patch", [{"diet": None}, {"allergens": None}])
def test_profile_rejects_null(client: TestClient, patch: dict) -> None:
    token = eval_token(client)["token"]
    assert client.patch("/api/auth/me", json=patch, headers=auth(token)).status_code == 422


def test_duplicate_email_with_other_capitals(client: TestClient) -> None:
    name = f"u{uuid.uuid4().hex[:10]}"
    first = {"email": f"{name}@example.com", "password": "secret123", "address": {"line1": "1 Test Road"}}
    second = {"email": f"{name.upper()}@example.com", "password": "secret123", "address": {"line1": "1 Test Road"}}
    assert client.post("/api/auth/signup", json=first).status_code == 201
    assert client.post("/api/auth/signup", json=second).status_code == 400
    assert client.post("/api/auth/login", json=second).status_code == 200


def test_public_key_is_refused_in_production() -> None:
    with pytest.raises(ValueError):
        Settings(ENVIRONMENT="production", SECRET_KEY="dev-secret-key-change-in-production")


def test_example_env_key_is_refused_in_production() -> None:
    with pytest.raises(ValueError):
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="super-secret-key-change-me-please-use-openssl-rand-hex-32",
        )