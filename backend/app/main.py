"""FastAPI application entry point."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .errors import register_exception_handlers
from .routers import auth as auth_router
from .routers import projects as projects_router
from .seed import seed_store
from .store import store

app = FastAPI(
    title="Visual Workspace API",
    version="1.0.0",
    summary="Backend contract expected by the Visual Workspace frontend.",
    description=(
        "REST implementation of the Visual Workspace diagramming API. "
        "Project endpoints require `Authorization: Bearer <token>`; obtain a token "
        "from `/api/v1/auth/login`. Projects are scoped to the authenticated user."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)
app.include_router(auth_router.router)
app.include_router(projects_router.router)


@app.get("/health", include_in_schema=False)
def health() -> dict[str, str]:
    return {"status": "ok"}


# Seed once at import so a freshly started server has demo data available.
seed_store(store)
