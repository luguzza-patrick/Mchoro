"""Persistence scenarios: restarts and container recreation must keep data."""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
import pytest

from .helpers import empty_document, login

if TYPE_CHECKING:
    from .conftest import ComposeStack

pytestmark = pytest.mark.integration

SEEDED_PROJECT_IDS = ["demo-architecture", "demo-flowchart", "demo-database"]


def test_app_restart_keeps_accounts_projects_and_tokens(
    compose_stack: ComposeStack,
    api: httpx.Client,
    register_user,
    demo_headers,
) -> None:
    user = register_user()
    created = api.post(
        "/api/v1/projects",
        headers=user.headers,
        json={"name": "Survives restart", "document": empty_document()},
    )
    assert created.status_code == 201
    project_id = created.json()["id"]

    seeded_before = api.get("/api/v1/projects", headers=demo_headers).json()

    compose_stack.restart_app()

    # The signing secret is stable, so the token issued before the restart is
    # still valid. A changed secret would break this.
    me = api.get("/api/v1/auth/me", headers=user.headers)
    assert me.status_code == 200
    assert me.json()["email"] == user.email

    reopened = api.get(f"/api/v1/projects/{project_id}", headers=user.headers)
    assert reopened.status_code == 200
    assert reopened.json()["name"] == "Survives restart"

    # Seeding is idempotent: restarting must not duplicate the demo projects.
    seeded_after = api.get("/api/v1/projects", headers=demo_headers).json()
    assert [item["id"] for item in seeded_after] == SEEDED_PROJECT_IDS
    assert seeded_after == seeded_before


def test_recreating_containers_keeps_the_postgres_volume(
    compose_stack: ComposeStack,
    api: httpx.Client,
    register_user,
) -> None:
    user = register_user()
    created = api.post(
        "/api/v1/projects",
        headers=user.headers,
        json={"name": "Survives down/up", "document": empty_document()},
    )
    assert created.status_code == 201
    project_id = created.json()["id"]

    # `docker compose down` removes containers and the network but keeps the
    # named volume; `up` must reconnect to the same database.
    compose_stack.down(remove_volumes=False)
    compose_stack.up(build=False)
    compose_stack.wait_ready()

    assert api.get(f"/api/v1/projects/{project_id}", headers=user.headers).status_code == 200

    headers = login(api, user.email, user.password)
    reopened = api.get(f"/api/v1/projects/{project_id}", headers=headers)
    assert reopened.status_code == 200
    assert reopened.json()["name"] == "Survives down/up"

    demo_projects = api.get(
        "/api/v1/projects",
        headers=login(api, "demo@reportify.dev", "demo1234"),
    ).json()
    assert [item["id"] for item in demo_projects] == SEEDED_PROJECT_IDS
