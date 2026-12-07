# Backend integration boundary

The frontend uses the real FastAPI backend. `HttpWorkspaceApi` implements
`WorkspaceApi` against the `/api/v1` routes and is exported as the app-wide
`workspaceApi` singleton from `src/features/workspace/api.ts`. All project CRUD
and document saves go through this boundary.

`MockWorkspaceApi` still implements the same interface, but only as a test double
for unit tests. The application never selects it at runtime.

## Connection

The default base URL is `http://127.0.0.1:8091/api/v1`. Override it with
`VITE_API_BASE_URL`. Until a login screen exists, the client signs in the seeded
demo account using `VITE_DEMO_EMAIL` / `VITE_DEMO_PASSWORD` and retries once on a
`401`.

| Operation | Method | Path |
| --- | --- | --- |
| Log in | POST | /api/v1/auth/login |
| List projects | GET | /api/v1/projects |
| Open project | GET | /api/v1/projects/{id} |
| Create | POST | /api/v1/projects |
| Rename | PATCH | /api/v1/projects/{id} |
| Save document | PUT | /api/v1/projects/{id}/document |
| Duplicate | POST | /api/v1/projects/{id}/duplicate |
| Delete | DELETE | /api/v1/projects/{id} |

The backend is the source of truth. `HttpWorkspaceApi.restore()` is a no-op and
there is no browser recovery cache in the real client.

## Data and concurrency

The client sends `DiagramDocument` with schemaVersion 1, node IDs, attached
edges, viewport and settings. The backend validates this schema, including unique
IDs and edges that reference existing nodes.

Saves carry a monotonically increasing revision. The backend rejects stale
writes with `409` and the editor surfaces the conflict. The browser serializes
saves and debounces changes by 700 ms.

## Scope and follow-up

Implemented: React Flow 12 (MIT), structured editable templates, searchable
library, drag/drop, connections, resizing, labels, fill, font weight/size,
selection, copy/paste, duplication, deletion, undo/redo, pan/zoom, grid/snap,
real project CRUD and saves, demo login, JSON/PNG/SVG export, and an in-app API
request log.

Not implemented: a login screen, user management, authorization UI,
collaboration, AI, grouping, advanced layers, freehand, asset upload, or
comprehensive UML/ERP libraries. Image export captures the current canvas
viewport; JSON retains all structured objects.
