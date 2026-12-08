"""FastAPI application entry point."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .database import init_db
from .errors import register_exception_handlers
from .routers import auth as auth_router
from .routers import projects as projects_router
from .seed import seed_store
from .store import store

STATIC_DIR = Path(
    os.getenv(
        "REPORTIFY_STATIC_DIR", str(Path(__file__).resolve().parent.parent / "static")
    )
).resolve()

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


def _frontend_shell() -> Path | None:
    """Return the built SPA entry document when a frontend build is present."""

    for filename in ("index.html", "_shell.html"):
        candidate = STATIC_DIR / filename
        if candidate.is_file():
            return candidate
    return None


if STATIC_DIR.is_dir() and _frontend_shell() is not None:

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str) -> FileResponse:
        """Serve built assets and fall back to the SPA shell for app routes."""

        # Unknown API paths must stay API 404s instead of returning HTML.
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404)

        if full_path:
            candidate = (STATIC_DIR / full_path).resolve()
            if candidate.is_relative_to(STATIC_DIR) and candidate.is_file():
                return FileResponse(candidate)

        shell = _frontend_shell()
        if shell is None:
            raise HTTPException(status_code=404)
        return FileResponse(shell)


# Create tables once and seed the demo data if the database is empty. Both
# operations are idempotent, so restarts preserve existing data.
init_db()
seed_store(store)
