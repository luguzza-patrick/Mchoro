"""Shared fixtures and document builders for the Compose integration suite."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import httpx

DEMO_EMAIL = "demo@reportify.dev"
DEMO_PASSWORD = "demo1234"

# Keep passwords above the 8-character minimum enforced by the API.
TEST_PASSWORD = "integration-password-123"


def unique_email(prefix: str = "it") -> str:
    """Return an email that cannot collide with another test or a seed row."""

    return f"{prefix}-{uuid4().hex}@example.com"


def empty_document() -> dict[str, Any]:
    return {
        "schemaVersion": 1,
        "nodes": [],
        "edges": [],
        "viewport": {"x": 0, "y": 0, "zoom": 1},
        "settings": {"gridVisible": True, "snapToGrid": True},
    }


def sample_document(label: str = "Start") -> dict[str, Any]:
    return {
        "schemaVersion": 1,
        "nodes": [
            {
                "id": "a",
                "type": "workspace",
                "position": {"x": 0, "y": 0},
                "data": {
                    "label": label,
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


def one_node_document(label: str) -> dict[str, Any]:
    document = empty_document()
    document["nodes"] = [
        {
            "id": "only",
            "type": "workspace",
            "position": {"x": 0, "y": 0},
            "data": {
                "label": label,
                "subtitle": "",
                "kind": "rectangle",
                "tone": "blue",
                "fontSize": 13,
                "bold": True,
            },
        }
    ]
    return document


def login(api: httpx.Client, email: str, password: str = TEST_PASSWORD) -> dict[str, str]:
    """Log in and return bearer headers for the account."""

    response = api.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
