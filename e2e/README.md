# End-to-end tests

Playwright tests that run against the real [`docker-compose.yaml`](../docker-compose.yaml)
stack: the built React frontend, FastAPI, and PostgreSQL.

## Setup

```sh
cd e2e
npm ci
npx playwright install chromium
```

## Run

```sh
npm test
```

This builds an isolated Compose project, waits for `/health`, runs the tests,
then removes its containers, image, and PostgreSQL volume. It uses a free host
port, so it does not conflict with a stack already running on `8091`.

Other commands:

```sh
npm run test:headed   # watch the browser
npm run test:ui       # Playwright UI mode
npm run test:debug    # step through with the inspector
```

To run against an already-running instance instead of starting Compose:

```sh
E2E_BASE_URL=http://127.0.0.1:8091 npm test
```

## What the test covers

`tests/architecture.spec.ts` performs one end-to-end user journey:

1. **Login** — the app currently has no login form, so its HTTP adapter signs in
   the seeded demo account automatically. The test waits for the real
   `POST /api/v1/auth/login` response and asserts it returns a token for
   `demo@reportify.dev`.
2. **Create a diagram** — creates a new diagram from the dashboard, adds three
   nodes through the component library, and names them after this solution:
   `Browser · React SPA`, `FastAPI backend`, and `PostgreSQL`.
3. **Connect the architecture** — drags edges between the node handles and
   labels them `REST /api/v1` and `SQLAlchemy`.
4. **Persist and reopen** — waits for the revisioned autosave, reloads the page,
   and verifies the diagram name, nodes, connections, and labels come back from
   the API/PostgreSQL instead of React memory.

## Isolation

Each normal run creates a unique Compose project, image tag, host port, and
volume name through a generated Compose override file. Teardown uses
`docker compose down -v` only for that throwaway project, never the real
`reportify-postgres` volume.
