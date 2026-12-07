# Workspace API boundary

`frontend/src/features/workspace/mock-api.ts` defines the typed seam between UI and persistence. The owner's real service replaces the adapter; UI code must not depend on mock internals.

## Interface

```ts
interface WorkspaceApi {
  list(): Promise<Project[]>;
  get(id: string): Promise<Project>;
  create(name: string, document: DiagramDocument): Promise<Project>;
  rename(id: string, name: string): Promise<Project>;
  duplicate(id: string): Promise<Project>;
  delete(id: string): Promise<void>;
  save(id: string, document: DiagramDocument, revision: number): Promise<Project>;
}
```

`mockApi` is the exported singleton currently used by the editor and dashboard. Replace that instance with an HTTP implementation without changing callers.

## Intended HTTP contract

The machine-readable contract for these endpoints (methods, bodies, responses, auth) is [`openapi.yaml`](../../openapi.yaml) at the repository root.

| Operation | Method | Path |
| --- | --- | --- |
| List projects | GET | `/api/v1/projects` |
| Open project | GET | `/api/v1/projects/{id}` |
| Create | POST | `/api/v1/projects` |
| Rename | PATCH | `/api/v1/projects/{id}` |
| Save document | PUT | `/api/v1/projects/{id}/document` |
| Duplicate | POST | `/api/v1/projects/{id}/duplicate` |
| Delete | DELETE | `/api/v1/projects/{id}` |

Request/response bodies should carry the `Project` / `DiagramDocument` shapes from [data-model.md](data-model.md). The backend must validate the document schema and enforce the same invariants.

## Mock behaviour

### Transactions

Every method records a transaction: `{ id, method, path, status, timestamp, revision? }` with the path prefixed by `/api/v1`. Records are newest-first and each simulated call adds ~150 ms latency. Status is always `200` in the mock, including calls that subsequently reject (e.g. save conflicts). The editor's "Mock API" modal displays this log.

### Persistence and recovery

- Storage key: `visual-workspace-demo-v1` in `localStorage`.
- Persistence happens after mutating calls (create, rename, save, delete); `duplicate` persists via `create`.
- `restore()` is called on editor and dashboard mount. It only accepts a JSON array of objects with string `id`, string `name`, numeric `revision`, and a document that passes `validateDocument`. If anything is malformed, the whole recovery payload is discarded and the in-memory seed set is kept; damaged data is never partially applied.
- Storage access is guarded for non-browser contexts. There is no server persistence, cookie, or auth.

### Semantics

- `create` trims the name and falls back to "Untitled diagram" when blank; the document is validated before storing; `revision` starts at `0`; the new project is placed first.
- `get`/`find` throw `Project not found.` for unknown IDs.
- `rename` trims; blank input keeps the existing name; updates `updatedAt`.
- `duplicate` performs `create("<name> (copy)", deep copy of document)`, so copies share no mutable document state.
- `delete` records the transaction and removes the project; deleting a missing ID is a no-op.
- `save` validates the document, then rejects when `revision <= project.revision` with `Save conflict: a newer revision already exists.` On success it stores a deep copy, sets `revision`, and updates `updatedAt`.
- All reads return deep copies, so callers cannot mutate stored state.

### Concurrency expectations

The mock serializes saves in the editor (one in-flight save chained to the next) and debounces edits by 700 ms. The revision check is deliberately simple; a real backend should implement optimistic concurrency keyed on the revision read by the client and return a conflict response for stale writes. Multi-client editing is not supported.

## Extending

When implementing the real service:

1. Implement `WorkspaceApi` against the HTTP endpoints above.
2. Re-export it as `mockApi` (or migrate callers to a provider).
3. Keep document validation on the server; never trust client payloads.
4. Remove browser recovery or keep it strictly as an offline cache; do not treat it as a source of truth.
