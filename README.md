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

The backend listens on `127.0.0.1:8091` by default; override it with
`make PORT=<port> dev`. If you change the backend port, point the frontend at the
new URL with `VITE_API_BASE_URL` in `frontend/.env.local`:

```env
VITE_API_BASE_URL=http://127.0.0.1:9000/api/v1
```

See [`backend/README.md`](./backend/README.md) and
[`frontend/README.md`](./frontend/README.md) for details.

## Docker

The root [`Dockerfile`](./Dockerfile) builds the frontend with Node, then copies
the static build into a Python image where FastAPI serves both the API and the
app on port **8091**.

### SQLite with persistent data (default)

Use Compose so the database lives on a named volume instead of inside the
container:

```sh
docker compose up -d --build
```

The SQLite file is `/data/reportify.db` inside the container, backed by the
volume `reportify-data`. Because of that:

- rebuilding the image after code changes (`docker compose up -d --build`)
  keeps every user and project;
- stopping or recreating the container keeps them;
- `docker compose down` removes the container but **keeps** the volume;
- `docker compose down -v` deletes the volume and the data with it — avoid it
  unless you want a clean reset.

Open <http://localhost:8091>. The demo account (`demo@reportify.dev` /
`demo1234`) is seeded only on the first start; later starts reuse the existing
database.

Set a real JWT secret in a local `.env` file (Compose reads it automatically):

```env
REPORTIFY_SECRET_KEY=replace-with-a-long-random-string
```

Back up and restore the volume:

```sh
# backup -> ./reportify-data.tgz
docker run --rm -v reportify-data:/data -v "$PWD":/backup alpine \
  tar czf /backup/reportify-data.tgz -C /data .

# restore (replaces the current contents)
docker run --rm -v reportify-data:/data -v "$PWD":/backup alpine \
  sh -c 'rm -rf /data/* && tar xzf /backup/reportify-data.tgz -C /data'
```

### PostgreSQL instead of SQLite

The image bundles the `psycopg` driver, so the same build runs on PostgreSQL
with no Dockerfile or code change. Start it with the override file:

```sh
docker compose -f compose.yaml -f compose.postgres.yaml up -d --build
```

PostgreSQL keeps its data in the `reportify-postgres` volume. Credentials
default to `reportify`/`reportify` and can be overridden with `POSTGRES_USER`,
`POSTGRES_PASSWORD`, and `POSTGRES_DB`. Switching backends does not copy rows
between them; export and re-import if you need that.

To point a locally running backend at your own PostgreSQL container, a plain
standard URL is enough (it is rewritten to use the bundled `psycopg` driver):

```sh
docker run -d --name reportify-postgres \
  -e POSTGRES_USER=reportify -e POSTGRES_PASSWORD=reportify \
  -e POSTGRES_DB=reportify -p 5432:5432 \
  -v reportify-postgres:/var/lib/postgresql/data postgres:16-alpine

cd backend
REPORTIFY_DATABASE_URL=postgresql://reportify:reportify@localhost:5432/reportify \
  make dev
```

### Plain `docker run`

```sh
docker build -t reportify .
docker run --rm -p 8091:8091 -v reportify-data:/data reportify
```

The `-v reportify-data:/data` is what makes the data persistent — without it
each container gets its own throwaway database. The image defaults to
`VITE_API_BASE_URL=/api/v1`; override it with
`--build-arg VITE_API_BASE_URL=https://api.example.com/api/v1` if needed, or
point at another database with
`-e REPORTIFY_DATABASE_URL=postgresql+psycopg://...`.

Tables are created automatically on startup. Note that `init_db()` only creates
missing tables; it does not alter existing ones, so a change to
`backend/app/db_models.py` needs a migration on a database that already holds
data.

