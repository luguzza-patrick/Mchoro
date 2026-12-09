"""Project CRUD, validation, isolation, and concurrency against the Compose API."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from threading import Barrier

import httpx
import pytest

from .helpers import empty_document, one_node_document, sample_document

pytestmark = pytest.mark.integration

SEEDED_PROJECT_IDS = ["demo-architecture", "demo-flowchart", "demo-database"]


def test_seeded_demo_projects_are_available(api: httpx.Client, demo_headers) -> None:
    response = api.get("/api/v1/projects", headers=demo_headers)

    assert response.status_code == 200
    projects = response.json()
    # Mutating tests use fresh accounts, so the seed list stays untouched.
    assert [project["id"] for project in projects] == SEEDED_PROJECT_IDS
    assert projects[0]["name"] == "Commerce system architecture"
    assert projects[0]["revision"] == 0
    assert len(projects[0]["document"]["nodes"]) == 8
    assert len(projects[0]["document"]["edges"]) == 7
    assert projects[0]["updatedAt"] == "2026-12-07T14:30:00Z"


def test_full_project_lifecycle(api: httpx.Client, register_user) -> None:
    user = register_user()

    created = api.post(
        "/api/v1/projects",
        headers=user.headers,
        json={"name": "  Integration diagram  ", "document": sample_document()},
    )
    assert created.status_code == 201
    project = created.json()
    project_id = project["id"]
    assert project["name"] == "Integration diagram"
    assert project["description"] == ""
    assert project["revision"] == 0

    listed = api.get("/api/v1/projects", headers=user.headers)
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [project_id]

    opened = api.get(f"/api/v1/projects/{project_id}", headers=user.headers)
    assert opened.status_code == 200
    assert opened.json()["document"] == sample_document()

    renamed = api.patch(
        f"/api/v1/projects/{project_id}",
        headers=user.headers,
        json={"name": "  Renamed diagram  "},
    )
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Renamed diagram"

    blank_rename = api.patch(
        f"/api/v1/projects/{project_id}",
        headers=user.headers,
        json={"name": "   "},
    )
    assert blank_rename.status_code == 200
    assert blank_rename.json()["name"] == "Renamed diagram"

    saved = api.put(
        f"/api/v1/projects/{project_id}/document",
        headers=user.headers,
        json={"document": empty_document(), "revision": 1},
    )
    assert saved.status_code == 200
    assert saved.json()["revision"] == 1
    assert saved.json()["document"] == empty_document()

    reopened = api.get(f"/api/v1/projects/{project_id}", headers=user.headers)
    assert reopened.json()["revision"] == 1
    assert reopened.json()["document"] == empty_document()

    deleted = api.delete(f"/api/v1/projects/{project_id}", headers=user.headers)
    assert deleted.status_code == 204
    assert deleted.content == b""

    assert api.get(f"/api/v1/projects/{project_id}", headers=user.headers).status_code == 404
    assert api.delete(f"/api/v1/projects/{project_id}", headers=user.headers).status_code == 404


def test_new_projects_appear_first(api: httpx.Client, register_user) -> None:
    user = register_user()

    first = api.post(
        "/api/v1/projects",
        headers=user.headers,
        json={"name": "First", "document": empty_document()},
    ).json()
    second = api.post(
        "/api/v1/projects",
        headers=user.headers,
        json={"name": "Second", "document": empty_document()},
    ).json()

    listed = api.get("/api/v1/projects", headers=user.headers).json()
    assert [project["id"] for project in listed] == [second["id"], first["id"]]


def test_blank_project_name_uses_the_default(api: httpx.Client, register_user) -> None:
    user = register_user()

    response = api.post(
        "/api/v1/projects",
        headers=user.headers,
        json={"name": "   ", "document": empty_document()},
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Untitled diagram"


def test_stale_revision_is_rejected_without_overwriting(
    api: httpx.Client, register_user
) -> None:
    user = register_user()
    project_id = api.post(
        "/api/v1/projects",
        headers=user.headers,
        json={"name": "Concurrency", "document": sample_document()},
    ).json()["id"]

    first = api.put(
        f"/api/v1/projects/{project_id}/document",
        headers=user.headers,
        json={"document": empty_document(), "revision": 2},
    )
    assert first.status_code == 200

    stale = api.put(
        f"/api/v1/projects/{project_id}/document",
        headers=user.headers,
        json={"document": sample_document(), "revision": 2},
    )
    assert stale.status_code == 409
    assert stale.json()["code"] == "revision_conflict"

    current = api.get(f"/api/v1/projects/{project_id}", headers=user.headers).json()
    assert current["revision"] == 2
    assert current["document"] == empty_document()


def test_concurrent_saves_allow_only_one_winner(api: httpx.Client, register_user) -> None:
    """Two clients writing revision 1 must yield one 200 and one 409."""

    user = register_user()
    project_id = api.post(
        "/api/v1/projects",
        headers=user.headers,
        json={"name": "Race", "document": empty_document()},
    ).json()["id"]
    barrier = Barrier(2)

    def save(label: str) -> httpx.Response:
        barrier.wait()
        with httpx.Client(base_url=api.base_url, timeout=30.0) as client:
            return client.put(
                f"/api/v1/projects/{project_id}/document",
                headers=user.headers,
                json={"document": one_node_document(label), "revision": 1},
            )

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = [future.result() for future in (pool.submit(save, "A"), pool.submit(save, "B"))]

    assert sorted(response.status_code for response in responses) == [200, 409]
    conflict = next(response for response in responses if response.status_code == 409)
    assert conflict.json()["code"] == "revision_conflict"

    current = api.get(f"/api/v1/projects/{project_id}", headers=user.headers).json()
    assert current["revision"] == 1
    assert current["document"]["nodes"][0]["data"]["label"] in {"A", "B"}


def test_documents_are_validated_before_they_are_stored(
    api: httpx.Client, register_user
) -> None:
    user = register_user()
    project_id = api.post(
        "/api/v1/projects",
        headers=user.headers,
        json={"name": "Validation", "document": empty_document()},
    ).json()["id"]

    extra_key = empty_document()
    extra_key["unexpected"] = True

    dangling_edge = empty_document()
    dangling_edge["edges"] = [{"id": "e1", "source": "missing", "target": "also-missing"}]

    bad_zoom = empty_document()
    bad_zoom["viewport"]["zoom"] = 8

    for document in (extra_key, dangling_edge, bad_zoom):
        response = api.put(
            f"/api/v1/projects/{project_id}/document",
            headers=user.headers,
            json={"document": document, "revision": 1},
        )
        assert response.status_code == 400, response.text
        assert response.json()["code"] == "invalid_document"

    revision_zero = api.put(
        f"/api/v1/projects/{project_id}/document",
        headers=user.headers,
        json={"document": empty_document(), "revision": 0},
    )
    assert revision_zero.status_code == 400
    assert revision_zero.json()["code"] == "invalid_request"

    unchanged = api.get(f"/api/v1/projects/{project_id}", headers=user.headers).json()
    assert unchanged["revision"] == 0


def test_duplicate_makes_an_independent_deep_copy(
    api: httpx.Client, register_user
) -> None:
    user = register_user()
    original = api.post(
        "/api/v1/projects",
        headers=user.headers,
        json={"name": "Original", "document": sample_document()},
    ).json()

    duplicated = api.post(
        f"/api/v1/projects/{original['id']}/duplicate",
        headers=user.headers,
    )
    assert duplicated.status_code == 201
    copy = duplicated.json()
    assert copy["id"] != original["id"]
    assert copy["name"] == "Original (copy)"
    assert copy["revision"] == 0
    assert copy["document"] == original["document"]

    changed = deepcopy(copy["document"])
    changed["nodes"][0]["data"]["label"] = "Changed in copy"
    saved = api.put(
        f"/api/v1/projects/{copy['id']}/document",
        headers=user.headers,
        json={"document": changed, "revision": 1},
    )
    assert saved.status_code == 200

    reopened_original = api.get(
        f"/api/v1/projects/{original['id']}", headers=user.headers
    ).json()
    assert reopened_original["document"]["nodes"][0]["data"]["label"] == "Start"


def test_projects_are_isolated_between_accounts(
    api: httpx.Client, register_user, demo_headers
) -> None:
    owner = register_user()
    project = api.post(
        "/api/v1/projects",
        headers=owner.headers,
        json={"name": "Private", "document": empty_document()},
    ).json()
    other = register_user()

    assert api.get("/api/v1/projects", headers=other.headers).json() == []
    assert (
        api.get(f"/api/v1/projects/{project['id']}", headers=other.headers).status_code
        == 404
    )
    assert (
        api.patch(
            f"/api/v1/projects/{project['id']}",
            headers=other.headers,
            json={"name": "Stolen"},
        ).status_code
        == 404
    )
    assert (
        api.delete(f"/api/v1/projects/{project['id']}", headers=other.headers).status_code
        == 404
    )
    assert (
        api.post(
            f"/api/v1/projects/{project['id']}/duplicate", headers=other.headers
        ).status_code
        == 404
    )

    # Neither the owner's project nor the seeded demo projects are visible to
    # the other account, and the owner still sees the untouched project.
    assert api.get(f"/api/v1/projects/{project['id']}", headers=owner.headers).json()["name"] == "Private"
    assert api.get("/api/v1/projects/demo-architecture", headers=other.headers).status_code == 404
    demo_projects = api.get("/api/v1/projects", headers=demo_headers).json()
    assert "Stolen" not in [item["name"] for item in demo_projects]
