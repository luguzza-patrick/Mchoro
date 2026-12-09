"""Authentication scenarios exercised through the running Compose service."""

from __future__ import annotations

import httpx
import pytest

from .helpers import DEMO_EMAIL, DEMO_PASSWORD, TEST_PASSWORD, unique_email

pytestmark = pytest.mark.integration


def test_demo_account_can_log_in_and_read_its_profile(api: httpx.Client) -> None:
    response = api.post(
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

    me = api.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["id"] == body["user"]["id"]


def test_login_rejects_a_wrong_password(api: httpx.Client) -> None:
    response = api.post(
        "/api/v1/auth/login",
        json={"email": DEMO_EMAIL, "password": "definitely-not-the-password"},
    )

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_credentials"


@pytest.mark.parametrize(
    ("headers", "code"),
    [
        ({}, "unauthorized"),
        ({"Authorization": "Bearer not-a-real-token"}, "invalid_token"),
        ({"Authorization": "Basic abc"}, "unauthorized"),
    ],
)
def test_project_endpoints_reject_missing_or_invalid_credentials(
    api: httpx.Client, headers: dict[str, str], code: str
) -> None:
    response = api.get("/api/v1/projects", headers=headers)

    assert response.status_code == 401
    assert response.json()["code"] == code


def test_registration_creates_an_empty_workspace(api: httpx.Client, register_user) -> None:
    user = register_user()

    assert user.user["email"] == user.email
    projects = api.get("/api/v1/projects", headers=user.headers)
    assert projects.status_code == 200
    assert projects.json() == []


def test_registration_rejects_duplicate_emails_case_insensitively(
    api: httpx.Client, register_user
) -> None:
    user = register_user()

    response = api.post(
        "/api/v1/auth/register",
        json={
            "email": user.email.upper(),
            "password": TEST_PASSWORD,
            "name": "Duplicate",
        },
    )

    assert response.status_code == 409
    assert response.json()["code"] == "email_taken"


def test_registration_validates_the_payload(api: httpx.Client) -> None:
    short_password = api.post(
        "/api/v1/auth/register",
        json={"email": unique_email(), "password": "short"},
    )
    assert short_password.status_code == 400
    assert short_password.json()["code"] == "invalid_request"

    bad_email = api.post(
        "/api/v1/auth/register",
        json={"email": "not-an-email", "password": TEST_PASSWORD},
    )
    assert bad_email.status_code == 400
    assert bad_email.json()["code"] == "invalid_request"


def test_login_is_case_insensitive_for_the_email(api: httpx.Client, register_user) -> None:
    user = register_user()

    response = api.post(
        "/api/v1/auth/login",
        json={"email": user.email.upper(), "password": user.password},
    )

    assert response.status_code == 200
    assert response.json()["user"]["email"] == user.email
