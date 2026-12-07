"""Pydantic models mirroring the OpenAPI contract and frontend data model."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    model_validator,
)

ComponentKind = Literal[
    "rectangle",
    "rounded",
    "circle",
    "diamond",
    "database",
    "client",
    "browser",
    "server",
    "gateway",
    "service",
    "cache",
    "queue",
    "cloud",
    "text",
    "note",
    "entity",
]

Tone = Literal["mint", "blue", "amber", "rose", "plain"]

FiniteFloat = Annotated[float, Field(allow_inf_nan=False)]
PositiveFiniteFloat = Annotated[float, Field(gt=0, allow_inf_nan=False)]


class Point(BaseModel):
    model_config = ConfigDict(extra="allow")

    x: FiniteFloat
    y: FiniteFloat


class Viewport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    x: FiniteFloat
    y: FiniteFloat
    zoom: Annotated[float, Field(ge=0.1, le=4, allow_inf_nan=False)]


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gridVisible: bool
    snapToGrid: bool


class ShapeData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: Annotated[str, Field(max_length=1000)]
    subtitle: Annotated[str, Field(max_length=1000)]
    kind: ComponentKind
    tone: Tone
    fontSize: Annotated[float, Field(ge=8, le=72, allow_inf_nan=False)]
    bold: bool


class DiagramNode(BaseModel):
    """A React Flow workspace node. Extra keys are preserved (passthrough)."""

    model_config = ConfigDict(extra="allow")

    id: str
    type: Literal["workspace"]
    position: Point
    width: PositiveFiniteFloat | None = None
    height: PositiveFiniteFloat | None = None
    data: ShapeData


class EdgeMarker(BaseModel):
    model_config = ConfigDict(extra="allow")

    type: Literal["arrow", "arrowclosed"]
    color: str | None = None
    width: FiniteFloat | None = None
    height: FiniteFloat | None = None
    orient: str | None = None


class Edge(BaseModel):
    """A React Flow edge. Extra keys are preserved (passthrough)."""

    model_config = ConfigDict(extra="allow")

    id: str
    source: str
    target: str
    type: str | None = None
    label: str | None = None
    markerEnd: str | EdgeMarker | None = None


class DiagramDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schemaVersion: Literal[1]
    nodes: Annotated[list[DiagramNode], Field(max_length=2000)]
    edges: Annotated[list[Edge], Field(max_length=5000)]
    viewport: Viewport
    settings: Settings

    @model_validator(mode="after")
    def check_graph_invariants(self) -> "DiagramDocument":
        ids: set[str] = set()
        for item in [*self.nodes, *self.edges]:
            if item.id in ids:
                raise ValueError("Every object must have a unique ID.")
            ids.add(item.id)

        node_ids = {node.id for node in self.nodes}
        for edge in self.edges:
            if edge.source not in node_ids or edge.target not in node_ids:
                raise ValueError("Connections must reference existing shapes.")
        return self


class Project(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    description: str
    updatedAt: datetime
    revision: Annotated[int, Field(ge=0)]
    document: DiagramDocument


class CreateProjectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    document: DiagramDocument


class RenameProjectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str


class SaveDocumentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document: DiagramDocument
    revision: Annotated[int, Field(ge=1)]


class ErrorResponse(BaseModel):
    message: str
    code: str | None = None


class User(BaseModel):
    """Public user shape. Password hashes never leave the store."""

    id: str
    email: EmailStr
    name: str
    createdAt: datetime


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: Annotated[str, Field(min_length=8, max_length=128)]
    name: Annotated[str, Field(max_length=100)] = ""


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: Annotated[str, Field(min_length=1, max_length=128)]


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: User
