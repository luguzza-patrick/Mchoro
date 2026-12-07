"""Project CRUD, validation, and concurrency tests."""

from __future__ import annotations

from copy import deepcopy

from fastapi.testclient import TestClient

from app.seed import DEMO_EMAIL


def empty_document() -> dict:
    return {
        "schemaVersion": 1,
        "nodes": [],
        "edges": [],
        "viewport": {"x": 0, "y": 0, "zoom": 1},
        "settings": {"gridVisible": True, "snapToGrid": True},
    }


def sample_document() -> dict:
    return {
        "schemaVersion": 1,
        "nodes": [
            {
                "id": "a",
                "type": "workspace",
                "position": {"x": 0, "y": 0},
                "data": {
                    "label": "Start",
                    "subtitle": "",
                    "kind": "rounded",
                    "tone": "mint",
                    "fontSize": 13,
                    "bold": True,
                },
            },
            {
                "id": "b",
                "type": "workspace",
                "position": {"x": 200, "y": 0},
                "data": {
                    "label": "End",
                    "subtitle": "",
                    "kind": "rounded",
                    "tone": "plain",
                    "fontSize": 13,
                    "bold": False,
                },
            },
        ],
        "edges": [{"id": "e1", "source": "a", "target": "b", "type": "smoothstep"}],
        "viewport": {"x": 10, "y": 20, "zoom": 1.5},
        "settings": {"gridVisible": True, "snapToGrid": False},
    }


def test_list_returns_seeded_projects(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/projects", headers=auth_headers)

    assert response.status_code == 200
    projects = response.json()
    assert [project["id"] for project in projects] == [
        "demo-architecture",
        "demo-flowchart",
        "demo-database",
    ]
    assert projects[0]["name"] == "Commerce system architecture"
    assert projects[0]["revision"] == 0
    assert projects[0]["description"] == "Clients, services & data"
    assert len(projects[0]["document"]["nodes"]) == 8
    assert len(projects[0]["document"]["edges"]) == 7
    assert projects[0]["updatedAt"] == "2026-12-07T14:30:00Z"


def test_get_returns_full_document(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/projects/demo-architecture", headers=auth_headers)

    assert response.status_code == 200
    document = response.json()["document"]
    assert document["schemaVersion"] == 1
    assert document["settings"] == {"gridVisible": True, "snapToGrid": True}
    assert document["nodes"][0]["id"] == "client"
    assert document["nodes"][0]["data"]["subtitle"] == "React · Web application"


def test_unknown_project_is_404(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/projects/missing", headers=auth_headers)

    assert response.status_code == 404
    assert response.json() == {"message": "Project not found.", "code": "not_found"}


def test_create_trims_name_and_places_project_first(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "  My diagram  ", "document": sample_document()},
    )

    assert response.status_code == 201
    project = response.json()
    assert project["name"] == "My diagram"
    assert project["description"] == ""
    assert project["revision"] == 0
    assert project["id"] != "demo-architecture"

    listed = client.get("/api/v1/projects", headers=auth_headers).json()
    assert listed[0]["id"] == project["id"]
    assert len(listed) == 4


def test_create_blank_name_uses_default(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "   ", "document": empty_document()},
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Untitled diagram"


def test_create_rejects_invalid_documents(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    extra_key = empty_document()
    extra_key["unexpected"] = True

    duplicate_ids = empty_document()
    duplicate_ids["nodes"] = sample_document()["nodes"]
    duplicate_ids["edges"] = [{"id": "a", "source": "a", "target": "b"}]

    dangling_edge = empty_document()
    dangling_edge["edges"] = [{"id": "e1", "source": "missing", "target": "also-missing"}]

    bad_zoom = empty_document()
    bad_zoom["viewport"]["zoom"] = 8

    cases = [extra_key, duplicate_ids, dangling_edge, bad_zoom]
    for document in cases:
        response = client.post(
            "/api/v1/projects",
            headers=auth_headers,
            json={"name": "Invalid", "document": document},
        )
        assert response.status_code == 400, response.text
        assert response.json()["code"] == "invalid_document"


def test_node_limit_is_enforced(client: TestClient, auth_headers: dict[str, str]) -> None:
    document = empty_document()
    document["nodes"] = [
        {
            "id": f"node-{index}",
            "type": "workspace",
            "position": {"x": index, "y": 0},
            "data": {
                "label": "Node",
                "subtitle": "",
                "kind": "rectangle",
                "tone": "plain",
                "fontSize": 13,
                "bold": True,
            },
        }
        for index in range(2001)
    ]

    response = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Too many nodes", "document": document},
    )

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_document"


def test_rename_trims_and_blank_keeps_existing(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    renamed = client.patch(
        "/api/v1/projects/demo-flowchart",
        headers=auth_headers,
        json={"name": "  New flow  "},
    )
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "New flow"

    blank = client.patch(
        "/api/v1/projects/demo-flowchart",
        headers=auth_headers,
        json={"name": "   "},
    )
    assert blank.status_code == 200
    assert blank.json()["name"] == "New flow"


def test_rename_unknown_project_is_404(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.patch(
        "/api/v1/projects/missing",
        headers=auth_headers,
        json={"name": "Nope"},
    )

    assert response.status_code == 404


def test_save_advances_revision_and_replaces_document(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.put(
        "/api/v1/projects/demo-architecture/document",
        headers=auth_headers,
        json={"document": sample_document(), "revision": 1},
    )

    assert response.status_code == 200
    project = response.json()
    assert project["revision"] == 1
    assert project["document"] == sample_document()
    assert project["updatedAt"] != "2026-12-07T14:30:00Z"

    reopened = client.get("/api/v1/projects/demo-architecture", headers=auth_headers)
    assert reopened.json()["document"] == sample_document()
    assert reopened.json()["revision"] == 1


def test_stale_revision_is_rejected_without_overwriting(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    first = client.put(
        "/api/v1/projects/demo-architecture/document",
        headers=auth_headers,
        json={"document": sample_document(), "revision": 2},
    )
    assert first.status_code == 200

    stale_document = empty_document()
    stale = client.put(
        "/api/v1/projects/demo-architecture/document",
        headers=auth_headers,
        json={"document": stale_document, "revision": 2},
    )

    assert stale.status_code == 409
    assert stale.json()["code"] == "revision_conflict"

    unchanged = client.get("/api/v1/projects/demo-architecture", headers=auth_headers).json()
    assert unchanged["revision"] == 2
    assert unchanged["document"] == sample_document()


def test_save_rejects_revision_zero(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.put(
        "/api/v1/projects/demo-architecture/document",
        headers=auth_headers,
        json={"document": empty_document(), "revision": 0},
    )

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_request"


def test_save_validates_the_document(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    invalid = sample_document()
    invalid["edges"][0]["target"] = "missing"

    response = client.put(
        "/api/v1/projects/demo-architecture/document",
        headers=auth_headers,
        json={"document": invalid, "revision": 1},
    )

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_document"
    assert (
        client.get("/api/v1/projects/demo-architecture", headers=auth_headers).json()["revision"]
        == 0
    )


def test_duplicate_is_an_independent_deep_copy(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.post(
        "/api/v1/projects/demo-architecture/duplicate",
        headers=auth_headers,
    )

    assert response.status_code == 201
    copy = response.json()
    assert copy["id"] != "demo-architecture"
    assert copy["name"] == "Commerce system architecture (copy)"
    assert copy["revision"] == 0
    assert copy["document"] == client.get(
        "/api/v1/projects/demo-architecture", headers=auth_headers
    ).json()["document"]

    changed = deepcopy(copy["document"])
    changed["nodes"][0]["data"]["label"] = "Changed in copy"
    saved = client.put(
        f"/api/v1/projects/{copy['id']}/document",
        headers=auth_headers,
        json={"document": changed, "revision": 1},
    )
    assert saved.status_code == 200

    original = client.get("/api/v1/projects/demo-architecture", headers=auth_headers).json()
    assert original["document"]["nodes"][0]["data"]["label"] == "Web client"


def test_delete_removes_project(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.delete("/api/v1/projects/demo-database", headers=auth_headers)

    assert response.status_code == 204
    assert response.content == b""

    assert (
        client.get("/api/v1/projects/demo-database", headers=auth_headers).status_code == 404
    )
    assert (
        client.delete("/api/v1/projects/demo-database", headers=auth_headers).status_code == 404
    )


def test_projects_are_scoped_to_their_owner(client: TestClient) -> None:
    registered = client.post(
        "/api/v1/auth/register",
        json={"email": "other@example.com", "password": "hunter2hunter2"},
    )
    token = registered.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    assert client.get("/api/v1/projects", headers=headers).json() == []
    assert client.get("/api/v1/projects/demo-architecture", headers=headers).status_code == 404
    assert (
        client.patch(
            "/api/v1/projects/demo-architecture",
            headers=headers,
            json={"name": "Stolen"},
        ).status_code
        == 404
    )
    assert (
        client.delete("/api/v1/projects/demo-architecture", headers=headers).status_code == 404
    )

    # The owner still sees the untouched project.
    login = client.post(
        "/api/v1/auth/login",
        json={"email": DEMO_EMAIL, "password": "demo1234"},
    )
    owner_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    names = [
        project["name"]
        for project in client.get("/api/v1/projects", headers=owner_headers).json()
    ]
    assert "Stolen" not in names
    assert "Commerce system architecture" in names
