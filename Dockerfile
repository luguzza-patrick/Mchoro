# syntax=docker/dockerfile:1

# ---------------------------------------------------------------------------
# Frontend build: produce static assets plus the TanStack Start SPA shell.
# ---------------------------------------------------------------------------
FROM node:22-bookworm-slim AS frontend-build

WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./

# The browser talks to the same origin that serves the app by default.
ARG VITE_API_BASE_URL=/api/v1
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}

RUN npm run build:static

# ---------------------------------------------------------------------------
# Backend runtime: FastAPI + uvicorn, serving the frontend build as static files.
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS runtime

COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /uvx /bin/

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    REPORTIFY_STATIC_DIR=/app/static \
    PATH="/app/.venv/bin:$PATH"

# Containers run against PostgreSQL only; SQLite is a local-development
# fallback (the backend's own default). docker-compose.yaml supplies the URL:
#   REPORTIFY_DATABASE_URL=postgresql+psycopg://user:secret@db:5432/reportify

WORKDIR /app

# Install runtime dependencies first so application changes don't invalidate them.
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY backend/app ./app
COPY --from=frontend-build /app/frontend/.output/public ./static

# The container holds no mutable application state: PostgreSQL keeps the data
# on its own volume. Run as an unprivileged user anyway.
RUN useradd --create-home --uid 10001 app

USER app

# Most PaaS providers (Render, Cloud Run, Koyeb, ...) inject the port to listen
# on through $PORT. Locally and in docker-compose.yaml it stays 8091.
ENV PORT=8091

EXPOSE 8091

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import os, urllib.request; port = os.getenv('PORT', '8091'); urllib.request.urlopen('http://127.0.0.1:' + port + '/health', timeout=2)"]

# `exec` keeps uvicorn as PID 1 so it receives SIGTERM and shuts down cleanly.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8091}"]
