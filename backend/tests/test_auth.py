"""Authentication behaviour tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.auth import verify_password
from app.seed import DEMO_EMAIL, DEMO_PASSWORD, seed_store
from app.store import store


def test_projects_require_a_bearer_token(client: TestClient) -> None:
    response = client.get("/api/v1/projects")

    assert response.status_code == 401
    body = response.json()
    assert body["code"] == "unauthorized"
    assert "Authentication required" in body["message"]


def test_invalid_bearer_token_is_rejected(client: TestClient) -> None:
    response = client.get(
        "/api/v1/projects",
        headers={"Authorization": "Bearer not-a-real-token"},
    )

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_token"


def test_login_returns_token_and_user(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == DEMO_EMAIL
    assert body["user"]["name"] == "Demo User"
    assert "password" not in body["user"]
    assert "password_hash" not in body["user"]


def test_login_rejects_wrong_password(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": DEMO_EMAIL, "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.json() == {
        "message": "Invalid email or password.",
        "code": "invalid_credentials",
    }


def test_seeded_password_is_hashed(client: TestClient) -> None:
    record = store.find_user_by_email(DEMO_EMAIL)

    assert record is not None
    assert record.password_hash != DEMO_PASSWORD
    assert verify_password(DEMO_PASSWORD, record.password_hash)
    assert not verify_password("nope", record.password_hash)


def test_seeding_is_idempotent(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    seed_store(store)
    seed_store(store)

    projects = client.get("/api/v1/projects", headers=auth_headers).json()
    assert [project["id"] for project in projects] == [
        "demo-architecture",
        "demo-flowchart",
        "demo-database",
    ]


def test_me_returns_the_token_owner(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/auth/me", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["email"] == DEMO_EMAIL


def test_register_creates_an_empty_workspace(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "new@example.com", "password": "hunter2hunter2", "name": "  New User  "},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["user"]["name"] == "New User"
    headers = {"Authorization": f"Bearer {body['access_token']}"}

    projects = client.get("/api/v1/projects", headers=headers)
    assert projects.status_code == 200
    assert projects.json() == []


def test_register_rejects_duplicate_email(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": DEMO_EMAIL.upper(), "password": "hunter2hunter2"},
    )

    assert response.status_code == 409
    assert response.json()["code"] == "email_taken"


def test_register_validates_input(client: TestClient) -> None:
    short_password = client.post(
        "/api/v1/auth/register",
        json={"email": "short@example.com", "password": "short"},
    )
    assert short_password.status_code == 400
    assert short_password.json()["code"] == "invalid_request"

    bad_email = client.post(
        "/api/v1/auth/register",
        json={"email": "not-an-email", "password": "hunter2hunter2"},
    )
    assert bad_email.status_code == 400
    assert bad_email.json()["code"] == "invalid_request"
