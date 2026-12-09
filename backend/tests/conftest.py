"""Shared pytest fixtures."""

from __future__ import annotations

import os

# Default the suite to a private in-memory database. This must happen before
# app.database is imported, because the engine is configured at import time.
# An explicit REPORTIFY_DATABASE_URL is left untouched so the same suite can be
# run against PostgreSQL (or any other backend) without editing the tests.
os.environ.setdefault("REPORTIFY_DATABASE_URL", "sqlite://")

from collections.abc import Iterator  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.seed import DEMO_EMAIL, DEMO_PASSWORD, seed_store  # noqa: E402
from app.store import store  # noqa: E402


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--integration",
        action="store_true",
        default=False,
        help="run integration tests against docker-compose.yaml (starts Docker)",
    )


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    if config.getoption("--integration"):
        return

    skip = pytest.mark.skip(
        reason="integration test: pass --integration to run against Docker Compose"
    )
    for item in items:
        if "integration" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(autouse=True)
def fresh_store() -> Iterator[None]:
    store.clear()
    seed_store(store)
    yield
    store.clear()


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def demo_token(client: TestClient) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture
def auth_headers(demo_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {demo_token}"}
