# Integration tests

Cross-service tests that run against the real [`docker-compose.yaml`](../docker-compose.yaml)
stack: the built frontend served by FastAPI, the API itself, and PostgreSQL.

These tests are intentionally separate from the backend unit tests in
[`backend/tests`](../backend/tests). Anything here should exercise the running
Compose stack rather than importing backend modules.

## Setup

```sh
cd integration
uv sync
```

## Run

```sh
cd integration
uv run pytest
```

Each run builds an isolated Compose project with its own image tag, host port,
PostgreSQL credentials, and volume name, waits for both containers to be healthy,
runs the tests, then removes only that throwaway stack and volume. It never
touches a developer's running stack or the real `reportify-postgres` volume.

## What is covered

- Container and process wiring: both services healthy, app backed by PostgreSQL
  (verified through `psql`), built frontend shell/assets/SPA fallback, and JSON
  errors for unknown API paths.
- Authentication through the running API: demo login, registration, validation,
  duplicate emails, and invalid/missing bearer tokens.
- Projects through the running API: CRUD, validation, duplication, per-account
  isolation, optimistic concurrency, and a real two-client revision race.
- Persistence: accounts, projects, and existing JWTs survive an app restart, and
  data survives container recreation via `docker compose down`/`up` without
  removing the named volume.
