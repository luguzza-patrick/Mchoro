# Reportify backend

FastAPI implementation of the Visual Workspace API in [`openapi.yaml`](../openapi.yaml).

The service keeps users and projects in an in-memory store and seeds three demo
projects on startup. Data is intentionally ephemeral and resets when the process
restarts.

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
| `app/main.py` | App assembly, CORS, exception handlers, startup seed |
| `app/models.py` | Pydantic models mirroring the OpenAPI contract |
| `app/store.py` | Thread-safe in-memory users/projects store |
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

The suite covers bearer auth, password hashing, registration/login, project
CRUD, document validation (including graph invariants and limits), optimistic
concurrency, duplication isolation, and per-user scoping.
