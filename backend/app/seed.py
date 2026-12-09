"""Seed users and starter projects matching the frontend templates."""

from __future__ import annotations

import os
from datetime import datetime, timezone

from .auth import hash_password
from .models import ComponentKind, DiagramDocument, Project, Tone
from .store import DatabaseStore

DEMO_EMAIL = "demo@reportify.dev"
DEMO_PASSWORD = "demo1234"
DEMO_USER_ID = "user-demo"
SEED_UPDATED_AT = datetime(2026, 12, 7, 14, 30, tzinfo=timezone.utc)

# The demo account has a published password, but the frontend has no login
# screen yet and authenticates as this user. Only disable seeding on a fresh
# database after adding a login/signup UI.
SEED_DEMO = os.getenv("REPORTIFY_SEED_DEMO", "true").strip().lower() not in {
    "0",
    "false",
    "no",
    "off",
}


def _node(
    node_id: str,
    kind: ComponentKind,
    x: float,
    y: float,
    label: str,
    tone: Tone = "plain",
    *,
    subtitle: str = "",
    height: float = 94,
) -> dict:
    return {
        "id": node_id,
        "type": "workspace",
        "position": {"x": x, "y": y},
        "width": 160,
        "height": height,
        "data": {
            "label": label,
            "subtitle": subtitle,
            "kind": kind,
            "tone": tone,
            "fontSize": 13,
            "bold": True,
        },
    }


def _edge(edge_id: str, source: str, target: str, label: str = "") -> dict:
    return {
        "id": edge_id,
        "source": source,
        "target": target,
        "label": label,
        "type": "smoothstep",
        "markerEnd": {"type": "arrowclosed"},
        "sourceHandle": "right",
        "targetHandle": "left",
    }


def _document(nodes: list[dict], edges: list[dict]) -> DiagramDocument:
    return DiagramDocument.model_validate(
        {
            "schemaVersion": 1,
            "nodes": nodes,
            "edges": edges,
            "viewport": {"x": 0, "y": 0, "zoom": 1},
            "settings": {"gridVisible": True, "snapToGrid": True},
        }
    )


def architecture_document() -> DiagramDocument:
    nodes = [
        _node("client", "client", 50, 250, "Web client", "plain"),
        _node("gateway", "gateway", 300, 250, "API Gateway", "mint"),
        _node("auth", "service", 560, 70, "Auth service", "blue"),
        _node("orders", "service", 560, 250, "Order service", "mint"),
        _node("notify", "service", 560, 430, "Notification service", "amber"),
        _node("users", "database", 830, 70, "Users database", "blue"),
        _node("db", "database", 830, 250, "PostgreSQL", "mint"),
        _node("queue", "queue", 830, 430, "Message queue", "amber"),
    ]
    subtitles = {
        "client": "React · Web application",
        "gateway": "REST · Routing & validation",
        "auth": "JWT · Identity & access",
        "orders": "Business logic",
        "notify": "Email · Push notifications",
        "users": "User profiles & sessions",
        "db": "Orders & transactions",
        "queue": "Asynchronous events",
    }
    for node in nodes:
        node["data"]["subtitle"] = subtitles[node["id"]]

    edges = [
        _edge("e1", "client", "gateway", "HTTPS"),
        _edge("e2", "gateway", "auth", "Authenticate"),
        _edge("e3", "gateway", "orders", "REST API"),
        _edge("e4", "gateway", "notify", "Events"),
        _edge("e5", "auth", "users", "Read / Write"),
        _edge("e6", "orders", "db", "SQL"),
        _edge("e7", "notify", "queue", "Publish"),
    ]
    return _document(nodes, edges)


def workflow_document() -> DiagramDocument:
    nodes = [
        _node("start", "rounded", 60, 160, "Start", "mint"),
        _node("review", "rectangle", 300, 160, "Review request", "blue"),
        _node("decision", "diamond", 540, 150, "Approved?", "amber"),
        _node("end", "rounded", 800, 160, "Complete", "mint"),
    ]
    edges = [
        _edge("f1", "start", "review"),
        _edge("f2", "review", "decision"),
        _edge("f3", "decision", "end", "Yes"),
    ]
    return _document(nodes, edges)


def database_document() -> DiagramDocument:
    subtitle = "id · primary key\ncreated_at · timestamp"
    nodes = [
        _node("users", "entity", 80, 140, "Users", "blue", subtitle=subtitle, height=150),
        _node("orders", "entity", 370, 140, "Orders", "mint", subtitle=subtitle, height=150),
        _node("products", "entity", 660, 140, "Products", "amber", subtitle=subtitle, height=150),
    ]
    edges = [
        _edge("d1", "users", "orders", "1 : many"),
        _edge("d2", "products", "orders", "1 : many"),
    ]
    return _document(nodes, edges)


def seeded_projects() -> list[Project]:
    return [
        Project(
            id="demo-architecture",
            name="Commerce system architecture",
            description="Clients, services & data",
            updatedAt=SEED_UPDATED_AT,
            revision=0,
            document=architecture_document(),
        ),
        Project(
            id="demo-flowchart",
            name="Approval workflow",
            description="Processes & decisions",
            updatedAt=SEED_UPDATED_AT,
            revision=0,
            document=workflow_document(),
        ),
        Project(
            id="demo-database",
            name="Database schema",
            description="Entities & relationships",
            updatedAt=SEED_UPDATED_AT,
            revision=0,
            document=database_document(),
        ),
    ]


def seed_store(target: DatabaseStore) -> None:
    """Create the demo account once.

    The database now outlives the process, so seeding is idempotent: restarting
    the server keeps existing data instead of failing on a duplicate email.
    """

    if not SEED_DEMO:
        return

    if target.find_user_by_email(DEMO_EMAIL) is not None:
        return

    demo = target.create_user(
        email=DEMO_EMAIL,
        name="Demo User",
        password_hash=hash_password(DEMO_PASSWORD),
        user_id=DEMO_USER_ID,
        created_at=SEED_UPDATED_AT,
    )
    for project in seeded_projects():
        target.insert_seed_project(demo.id, project)
