"""Smoke tests for the process, container, and static-file wiring."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import httpx
import pytest

if TYPE_CHECKING:
    from .conftest import ComposeStack

pytestmark = pytest.mark.integration


def test_health_endpoint_reports_ok(api: httpx.Client) -> None:
    response = api.get("/health")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    assert response.json() == {"status": "ok"}


def test_frontend_shell_and_assets_are_served(api: httpx.Client) -> None:
    response = api.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    html = response.text
    assert "Diagram Editor" in html

    asset_match = re.search(r'src="(/assets/[^"]+\.js)"', html)
    assert asset_match, "the built frontend shell should reference a JS bundle"
    asset = api.get(asset_match.group(1))
    assert asset.status_code == 200
    assert "javascript" in asset.headers["content-type"]
    assert asset.content

    # Deep links must return the SPA shell instead of a 404.
    deep_link = api.get("/projects/does-not-exist")
    assert deep_link.status_code == 200
    assert deep_link.headers["content-type"].startswith("text/html")
    assert "Diagram Editor" in deep_link.text


def test_unknown_api_paths_stay_json_404s(api: httpx.Client) -> None:
    response = api.get("/api/v1/does-not-exist")

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/json")
    assert response.json()["code"] == "not_found"


def test_both_services_are_running_and_healthy(compose_stack: ComposeStack) -> None:
    services = {item["Service"]: item for item in compose_stack.ps()}

    assert {"app", "db"}.issubset(services)
    for name in ("app", "db"):
        assert services[name]["State"] == "running"
        assert services[name]["Health"] == "healthy"


def test_app_runs_on_postgresql(
    compose_stack: ComposeStack,
    api: httpx.Client,
    register_user,
) -> None:
    database_url = compose_stack.exec_app("printenv", "REPORTIFY_DATABASE_URL").strip()
    assert database_url.startswith("postgresql+psycopg://")
    assert "@db:5432/" in database_url

    assert compose_stack.db_query("SELECT current_database()") == compose_stack.postgres_db

    # A write made by the API is visible in the PostgreSQL container, proving the
    # app is not silently using a SQLite file inside the image.
    user = register_user()
    stored_email = compose_stack.db_query(
        f"SELECT email FROM users WHERE email = '{user.email}'"
    )
    assert stored_email == user.email
