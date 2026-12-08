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

# The default database is SQLite on the /data volume. Override this at runtime
# to use PostgreSQL without rebuilding — the psycopg driver ships in the image:
#   -e REPORTIFY_DATABASE_URL=postgresql+psycopg://user:secret@host:5432/reportify
ENV REPORTIFY_DATABASE_URL=sqlite:////data/reportify.db

WORKDIR /app

# Install runtime dependencies first so application changes don't invalidate them.
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY backend/app ./app
COPY --from=frontend-build /app/frontend/.output/public ./static

# /data is the only writable state in the image. It holds the SQLite database,
# so it MUST be a volume: rebuilding or replacing the container then keeps every
# account and project. `docker compose` mounts the named volume "reportify-data".
RUN useradd --create-home --uid 10001 app \
    && mkdir -p /data \
    && chown -R app:app /data

USER app

EXPOSE 8091
VOLUME ["/data"]

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8091/health', timeout=2)"]

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8091"]
