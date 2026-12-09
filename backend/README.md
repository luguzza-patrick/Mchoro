# Reportify backend

FastAPI implementation of the Visual Workspace API in [`openapi.yaml`](../openapi.yaml).

The service stores users and projects in a database through SQLAlchemy. It uses
SQLite by default and seeds three demo projects when the database is empty.
Data persists across restarts; remove the SQLite file to start over.

## Setup

```sh
cd backend
make sync   # uv sync
make dev    # uvicorn with autoreload on http://127.0.0.1:8091
```

`make help` lists every target. If `uv` is not on your `PATH`, the Makefile
falls back to `~/.local/bin/uv`; override with `make UV=/path/to/uv ...`.
Use `make run` for a non-reloading server, `make PORT=9000 dev` to change ports,
and `make test` to run the suite.

Interactive API docs: <http://127.0.0.1:8091/docs>

## Database configuration

The server connects to whatever `REPORTIFY_DATABASE_URL` points at. It accepts
any SQLAlchemy URL and defaults to a SQLite file next to the backend:

| Database | Example value |
| --- | --- |
| SQLite file (default) | `sqlite:///./reportify.db` |
| SQLite in memory | `sqlite://` |
| PostgreSQL | `postgresql://user:secret@localhost:5432/reportify` |

Plain `postgres://` and `postgresql://` URLs are rewritten to the bundled
`psycopg` driver, so no `+psycopg` suffix is required. (The explicit
`postgresql+psycopg://` form also works.)

```sh
export REPORTIFY_DATABASE_URL=sqlite:///./reportify.db
make dev
```

To develop against a PostgreSQL container like the one Docker Compose starts:

```sh
docker run -d --name reportify-postgres \
  -e POSTGRES_USER=reportify \
  -e POSTGRES_PASSWORD=reportify \
  -e POSTGRES_DB=reportify \
  -p 5432:5432 \
  -v reportify-postgres:/var/lib/postgresql/data \
  postgres:16-alpine

export REPORTIFY_DATABASE_URL=postgresql://reportify:reportify@localhost:5432/reportify
make dev
```

The SQLite file used for local development is created on first start: if its
directory is missing (for example a nested path), it is created automatically.
`make db-init` does the same without starting the server, and `make db-reset`
removes the local file so the next start re-seeds it. The default database file
(`backend/reportify.db`) is git-ignored.

Tables are created automatically on startup, and the demo account is only
seeded when it does not already exist, so restarts keep existing data. The
`psycopg` driver is a regular dependency, so switching to PostgreSQL only means
changing the URL. The first connection retries for a few seconds while a freshly
started database container finishes booting, and server-database connections are
pre-pinged so a restarted database does not leave broken pooled connections.

The store uses portable SQLAlchemy constructs and a dialect-neutral schema, so
the application code is identical for both. Containers run PostgreSQL only,
with the data on the `reportify-postgres` volume; SQLite is the local
development fallback (`backend/reportify.db`). See the root
[`README.md`](../README.md#docker) for the Compose setup and backups.

Schema changes are the one thing `create_all()` cannot do: it creates missing
tables but never alters existing ones, so an existing database with data needs
a migration when `app/db_models.py` changes.

## Demo account

| Email | Password |
| --- | --- |
| `demo@reportify.dev` | `demo1234` |

The demo user owns the seeded projects (`demo-architecture`, `demo-flowchart`,
`demo-database`). New accounts start with an empty workspace.

## Authentication

Passwords are hashed with Argon2. Log in to receive a JWT bearer token, then send
it on every project endpoint:

```sh
TOKEN=$(curl -s -X POST http://localhost:8091/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"demo@reportify.dev","password":"demo1234"}' \
  | python -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')

curl -H "Authorization: Bearer $TOKEN" http://localhost:8091/api/v1/projects
```

Set `REPORTIFY_SECRET_KEY` in the environment to replace the development JWT
signing secret.

## Serving the frontend build

Point `REPORTIFY_STATIC_DIR` at a built frontend directory (the output of
`npm run build:static` in `frontend/`, which writes `frontend/.output/public`)
and the backend serves those files at `/`. Unknown app routes fall back to the
generated SPA shell, while `/api/*` paths stay API requests.

```sh
REPORTIFY_STATIC_DIR=../frontend/.output/public make run
```

The Docker image sets this up automatically; see the root
[`README.md`](../README.md#docker).

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| POST | `/api/v1/auth/register` | no | Create an account and receive a token |
| POST | `/api/v1/auth/login` | no | Exchange email/password for a token |
| GET | `/api/v1/auth/me` | yes | Return the current user |
| GET | `/api/v1/projects` | yes | List the caller's projects |
| POST | `/api/v1/projects` | yes | Create a project |
| GET | `/api/v1/projects/{id}` | yes | Open a project |
| PATCH | `/api/v1/projects/{id}` | yes | Rename a project |
| DELETE | `/api/v1/projects/{id}` | yes | Delete a project |
| PUT | `/api/v1/projects/{id}/document` | yes | Save a document revision |
| POST | `/api/v1/projects/{id}/duplicate` | yes | Deep-copy a project |

Projects are scoped to the authenticated user; other users' IDs behave as `404`.
Saves use optimistic concurrency and stale revisions return `409`.

## Layout

| Module | Responsibility |
| --- | --- |
| `app/main.py` | App assembly, CORS, exception handlers, database init/seed |
| `app/models.py` | Pydantic models mirroring the OpenAPI contract |
| `app/database.py` | Engine/session setup from `REPORTIFY_DATABASE_URL` |
| `app/db_models.py` | SQLAlchemy tables for users and projects |
| `app/store.py` | Database-backed users/projects store |
| `app/auth.py` | Argon2 hashing, JWT issuing/decoding, bearer dependency |
| `app/seed.py` | Demo user and the three starter documents |
| `app/routers/auth.py` | Register / login / me |
| `app/routers/projects.py` | Project CRUD, saves, duplication |
| `app/errors.py` | `{message, code}` error responses |

## Tests

```sh
cd backend
uv run pytest
```

Tests run against a private in-memory SQLite database by default, so they never
touch the local `reportify.db` file. Set `REPORTIFY_DATABASE_URL` to run the
same suite against another backend:

```sh
make test-postgres   # clears and re-seeds TEST_DATABASE_URL
# or
REPORTIFY_DATABASE_URL=postgresql://sdip:sdip@localhost:5432/sdip_test make test
```

`TEST_DATABASE_URL` defaults to
`postgresql://sdip:sdip@localhost:5432/sdip_test`; override it with
`make TEST_DATABASE_URL=... test-postgres`. The target deletes all rows in that
database, so use a dedicated test database.

The suite covers bearer auth, password hashing, registration/login, project
CRUD, document validation (including graph invariants and limits), optimistic
concurrency, duplication isolation, and per-user scoping.

### Compose integration tests

The integration suite builds the real image and starts the full
[`docker-compose.yaml`](../docker-compose.yaml) stack (FastAPI + PostgreSQL).
It is opt-in because it needs Docker and a first-run build:

```sh
cd backend
make test-integration
# or
uv run pytest --integration tests/integration
```

Each run uses a unique Compose project, image, host port, and PostgreSQL volume,
so it never touches a running dev stack and never removes the real
`reportify-postgres` volume. The suite checks:

- the app and database containers become healthy and PostgreSQL is the backing
  store (a write is read back through `psql`);
- the built frontend shell, static assets, SPA fallback, and JSON `404` for
  unknown API paths;
- demo seeding and login, registration, auth failures, and per-user isolation;
- project CRUD, validation, duplication, optimistic concurrency, and a real
  two-client revision race;
- data, accounts, and existing JWTs survive an app restart, and data survives
  `docker compose down`/`up` without deleting the volume.
