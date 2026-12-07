# Backend integration boundary

This delivery is frontend-only. There is no real backend, authentication, or authorization. MockWorkspaceApi implements WorkspaceApi and simulates transactions against the intended `/api/v1` paths. Browser storage provides demo recovery; no requests are sent to a server.

## Replace the adapter

Implement WorkspaceApi using your HTTP service, then replace the exported `mockApi` instance. All project CRUD and saves pass through this boundary. The canvas uses `DiagramDocument` with schemaVersion 1, node IDs, attached edges, viewport and settings. Validate this schema on your backend as well as in the frontend.

| Operation | Method | Path |
| --- | --- | --- |
| List projects | GET | /api/v1/projects |
| Open project | GET | /api/v1/projects/{id} |
| Create | POST | /api/v1/projects |
| Rename | PATCH | /api/v1/projects/{id} |
| Save document | PUT | /api/v1/projects/{id}/document |
| Duplicate | POST | /api/v1/projects/{id}/duplicate |
| Delete | DELETE | /api/v1/projects/{id} |

The mock duplicate currently creates a deep copy through the create transaction. Save revisions increase monotonically and stale revisions are rejected. Add server-side optimistic concurrency based on the version read by a client for real multi-client access. The browser serializes saves and debounces changes by 700 ms.

## Scope and follow-up

Implemented: React Flow 12 (MIT), structured editable templates, searchable library, drag/drop, connections, resizing, labels, fill, font weight/size, selection, copy/paste, duplication, deletion, undo/redo, pan/zoom, grid/snap, mock project CRUD, browser recovery and JSON/PNG/SVG export.

Not implemented: real login, authorization, real server persistence, collaboration, AI, grouping, advanced layers, freehand, asset upload, comprehensive UML/ERP libraries, or an operational OpenAPI server. Generate your OpenAPI 3.1 contract from your backend when you implement it. Image export captures the current canvas viewport; JSON retains all structured objects.
