# Frontend specifications

Specifications for the Visual Workspace frontend that lives in [`frontend/`](../../frontend).

These documents describe the current implemented behaviour. When code and spec disagree, treat the code as authoritative and update the spec with the change.

| Document | Covers |
| --- | --- |
| [product-scope.md](product-scope.md) | Purpose, users, routes, stack, scope and non-goals |
| [data-model.md](data-model.md) | Project and `DiagramDocument` schema, validation rules, component registry, templates |
| [editor.md](editor.md) | Canvas editor UI, tools, selection, history, autosave, keyboard shortcuts |
| [dashboard.md](dashboard.md) | Project dashboard, search, create/rename/duplicate/delete, previews |
| [workspace-api.md](workspace-api.md) | `WorkspaceApi` boundary, backend client, request logging, revision conflicts |
| [import-export.md](import-export.md) | JSON/PNG/SVG export and JSON import rules |
| [quality-and-runtime.md](quality-and-runtime.md) | Rendering/SSR constraints, runtime behaviour, tests and commands |

## Status

The frontend talks to the real FastAPI backend through `HttpWorkspaceApi` (see [workspace-api.md](workspace-api.md)). Requests are authenticated with a bearer token from the seeded demo account; there is no login screen yet. `MockWorkspaceApi` remains only as a test double. Project data is persisted by the backend, with optimistic concurrency on document saves.

## Source layout

```
frontend/
  src/routes/                 TanStack Start file-based routes (/ and /projects)
  src/features/workspace/
    model.ts                  Document schema, types, validation, factories
    api.ts                    Exports the real HttpWorkspaceApi singleton
    http-api.ts               HTTP client for the FastAPI backend
    mock-api.ts               WorkspaceApi interface + test-double mock adapter
    templates.ts              Starter templates and seed projects
    library.ts                Component registry and icons
    editor.tsx                Canvas editor (dynamically imported, client only)
    dashboard.tsx             Project dashboard (dynamically imported, client only)
    panels.tsx                Component library and properties inspector
    diagram-node.tsx          Custom React Flow node renderer
    project-preview.tsx       SVG preview for dashboard cards
    export.ts                 JSON/PNG/SVG export helpers
  src/components/ui/          shadcn/Radix UI primitives
  src/styles.css              Design tokens and workspace layout styles
  docs/backend-integration.md Existing backend hand-off notes
```
