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
