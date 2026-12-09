# Reportify / Visual Workspace

## Ports

| Service | URL | Port |
| --- | --- | --- |
| Frontend (Vite dev server) | <http://localhost:8080> | **8080** |
| Backend (FastAPI) | <http://127.0.0.1:8091> | **8091** |

The frontend API adapter defaults to `http://127.0.0.1:8091/api/v1`, so the two
services line up out of the box.

## Start everything

Terminal 1 — backend:

```sh
cd backend
make dev
```

Terminal 2 — frontend:

```sh
cd frontend
npm run dev
```

Open <http://localhost:8080>.

The backend listens on `127.0.0.1:8091` by default and uses its local SQLite
file (`backend/reportify.db`) unless `REPORTIFY_DATABASE_URL` points elsewhere.
Override the port with `make PORT=<port> dev`. If you change the backend port,
point the frontend at the new URL with `VITE_API_BASE_URL` in
`frontend/.env.local`:

```env
VITE_API_BASE_URL=http://127.0.0.1:9000/api/v1
```

See [`backend/README.md`](./backend/README.md) and
[`frontend/README.md`](./frontend/README.md) for details.

## Deploy

The app is a single container plus PostgreSQL. Free, step-by-step recipes are in
[`docs/deployment.md`](./docs/deployment.md):

- **Render Free + Neon** — quickest fully free public URL (`render.yaml` is
  ready to use as a Blueprint; the service sleeps when idle).
- **Oracle Cloud Always Free + Docker Compose** — always on, own database,
  automatic HTTPS via Caddy (`deploy/oracle-cloud/`).

The container listens on `$PORT` (default `8091`), so it also runs on Cloud Run,
Koyeb, and similar platforms. Never store data on the container filesystem —
set `REPORTIFY_DATABASE_URL` to a managed PostgreSQL database.

**The frontend has no login screen yet:** it signs in as the seeded demo account
(`frontend/src/features/workspace/http-api.ts`). Keep `REPORTIFY_SEED_DEMO` at
its default (`true`) or the deployed app cannot authenticate. As a result, every
visitor to a public deployment shares the same demo workspace. `REPORTIFY_SEED_DEMO=false`
is only safe after a login/registration UI exists.

## Docker

The root [`Dockerfile`](./Dockerfile) builds the frontend with Node, then copies
the static build into a Python image where FastAPI serves both the API and the
app on port **8091**.

### App + PostgreSQL (default)

[`docker-compose.yaml`](./docker-compose.yaml) starts two services — the app and
a PostgreSQL 16 database:

```sh
docker compose up -d --build
```

The app waits for the database healthcheck before starting, and PostgreSQL keeps
its data in the `reportify-postgres` volume. Because of that:

- rebuilding the image after code changes (`docker compose up -d --build`)
  keeps every user and project;
- stopping or recreating the containers keeps them;
- `docker compose down` removes the containers but **keeps** the volume;
- `docker compose down -v` deletes the volume and the data with it — avoid it
  unless you want a clean reset.

Open <http://localhost:8091>. The demo account (`demo@reportify.dev` /
`demo1234`) is seeded only on the first start; later starts reuse the existing
database.

Optional settings go in a local `.env` file (Compose reads it automatically),
see [`.env.example`](./.env.example):

```env
REPORTIFY_SECRET_KEY=replace-with-a-long-random-string
REPORTIFY_PORT=8091            # host port; the app always listens on 8091
POSTGRES_USER=reportify
POSTGRES_PASSWORD=reportify
POSTGRES_DB=reportify
```

Useful commands:

```sh
docker compose ps             # container and health status
docker compose logs -f app    # follow the API and frontend logs
```

PostgreSQL is the only database in the containers; SQLite stays out of them
entirely and is only a local-development fallback (see below). Tables are
created automatically on startup. Note that `init_db()` only creates missing
tables; it does not alter existing ones, so a change to
`backend/app/db_models.py` needs a migration on a database that already holds
data.

Back up and restore PostgreSQL:

```sh
docker compose exec -T db pg_dump -U reportify reportify > backup.sql
docker compose exec -T db psql -U reportify reportify < backup.sql
```

### Plain `docker run`

The image needs a PostgreSQL URL; it does not run SQLite in a container. Put
both containers on a user-defined network so the app can resolve the database:

```sh
docker network create reportify
docker build -t reportify .

docker run -d --name reportify-postgres --network reportify \
  -e POSTGRES_USER=reportify -e POSTGRES_PASSWORD=reportify \
  -e POSTGRES_DB=reportify -v reportify-postgres:/var/lib/postgresql/data \
  postgres:16-alpine

docker run --rm -p 8091:8091 --network reportify \
  -e REPORTIFY_DATABASE_URL=postgresql+psycopg://reportify:reportify@reportify-postgres:5432/reportify \
  reportify
```

The image defaults to `VITE_API_BASE_URL=/api/v1`; override it with
`--build-arg VITE_API_BASE_URL=https://api.example.com/api/v1` if needed.

### Local SQLite fallback (no Docker)

SQLite is for local development only. The backend defaults to
`sqlite:///./reportify.db`, creates and seeds it on first start, and
`make db-reset` removes the file so the next start starts clean:

```sh
cd backend
make dev
```

The file (`backend/reportify.db`) is git-ignored and never shipped in an image.
To run the local backend against PostgreSQL instead, start the database (either
`docker compose up -d db` or the `docker run` above) and pass the URL:

```sh
cd backend
REPORTIFY_DATABASE_URL=postgresql://reportify:reportify@localhost:5432/reportify \
  make dev
```

### End-to-end tests

The Playwright suite in [`e2e/`](./e2e) builds and starts this Compose stack,
then logs in as the demo account, creates an architecture diagram in the UI,
saves it, and verifies it reopens from PostgreSQL:

```sh
cd e2e
npm ci
npx playwright install chromium
npm test
```

Each run uses an isolated Compose project, host port, image, and PostgreSQL
volume and removes them afterwards. See [`e2e/README.md`](./e2e/README.md) for
options, including running against an already-running instance.

### Troubleshooting

#### `Bind for 0.0.0.0:8091 failed: port is already allocated`

Something else is already publishing port 8091 — usually a container left over
from the plain `docker run` recipe above (one started without `--rm`). Find it
and remove it:

```sh
docker ps --filter publish=8091
docker rm -f <container-name>
docker compose up -d --build
```

Do not try to kill the owner by PID: Docker publishes ports with nftables DNAT,
so no host process holds 8091 and `kill -9 $(lsof -t -i:8091)` fails with the
`kill` usage message. The owner is always a container.

If the port is free but the container still refuses to attach its network
(healthy from inside, but unreachable on <http://localhost:8091>), rebuild the
project's network state:

```sh
docker compose down --remove-orphans
docker compose up -d --build
```

#### `volume "..." already exists but was not created by Docker Compose`

Harmless. The volume was created outside Compose (for example by the plain
`docker run` recipe) and Compose warns before reusing it; the data is still
mounted. Compose adds its own labels when it creates a volume, so the warning
goes away once Compose created it. Do not add `external: true`: that makes
`docker compose up` fail on a fresh machine where the volume does not exist yet.

