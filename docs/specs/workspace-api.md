# Workspace API boundary

`frontend/src/features/workspace/mock-api.ts` defines the typed `WorkspaceApi`
seam between UI and persistence. UI code only imports the `workspaceApi`
singleton from `frontend/src/features/workspace/api.ts`; it does not depend on a
specific adapter.

The app uses the real backend through `HttpWorkspaceApi`. `MockWorkspaceApi`
remains in the tree as a test double and is not selected at runtime.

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
  restore(): void;
  readonly transactions: Transaction[];
}
```

`api.ts` exports `new HttpWorkspaceApi()` as `workspaceApi`. The editor and
dashboard import that singleton. Swapping implementations does not change
callers.

## HTTP contract

The machine-readable contract for these endpoints (methods, bodies, responses,
auth) is [`openapi.yaml`](../../openapi.yaml) at the repository root. The FastAPI
implementation lives in [`backend/`](../../backend).

| Operation | Method | Path |
| --- | --- | --- |
| Log in | POST | `/api/v1/auth/login` |
| List projects | GET | `/api/v1/projects` |
| Open project | GET | `/api/v1/projects/{id}` |
| Create | POST | `/api/v1/projects` |
| Rename | PATCH | `/api/v1/projects/{id}` |
| Save document | PUT | `/api/v1/projects/{id}/document` |
| Duplicate | POST | `/api/v1/projects/{id}/duplicate` |
| Delete | DELETE | `/api/v1/projects/{id}` |

Request/response bodies carry the `Project` / `DiagramDocument` shapes from
[data-model.md](data-model.md). The backend validates the document schema and
enforces the same invariants.

## Real client behaviour

- Base URL defaults to `http://127.0.0.1:8091/api/v1`; override with
  `VITE_API_BASE_URL`.
- The client signs in the seeded demo account with `VITE_DEMO_EMAIL` /
  `VITE_DEMO_PASSWORD`, caches the bearer token in memory, de-duplicates
  concurrent logins, and retries a request once after a `401`.
- Every request is recorded in `transactions` as
  `{ id, method, path, status, timestamp, revision? }` for the in-app API log.
- `restore()` is a no-op: the server is the source of truth and no browser
  recovery cache is read.
- Network failures and non-2xx responses throw an `Error` whose message comes
  from the API's `{ message }` response when available.

## Mock behaviour (test double)

`MockWorkspaceApi` simulates the same operations for tests:

- Every method records a transaction with the path prefixed by `/api/v1`.
  Records are newest-first and each simulated call adds ~150 ms latency.
- Browser recovery uses storage key `visual-workspace-demo-v1` in
  `localStorage`. It is only used when this adapter is constructed directly in
  tests.
- `create` trims the name and falls back to "Untitled diagram" when blank;
  `revision` starts at `0`.
- `duplicate` performs `create("<name> (copy)", deep copy of document)`, so
  copies share no mutable document state.
- `save` rejects when `revision <= project.revision` with
  `Save conflict: a newer revision already exists.`; `delete` on a missing ID is
  a no-op.
- All reads return deep copies, so callers cannot mutate stored state.

## Concurrency expectations

The editor serializes saves (one in-flight save chained to the next) and
debounces edits by 700 ms. The backend implements optimistic concurrency keyed on
the revision read by the client and returns `409` for stale writes. Multi-client
editing is not supported.
