# Frontend specifications

Specifications for the Visual Workspace frontend that lives in [`frontend/`](../../frontend).

These documents describe the current implemented behaviour. When code and spec disagree, treat the code as authoritative and update the spec with the change.

| Document | Covers |
| --- | --- |
| [product-scope.md](product-scope.md) | Purpose, users, routes, stack, scope and non-goals |
| [data-model.md](data-model.md) | Project and `DiagramDocument` schema, validation rules, component registry, templates |
| [editor.md](editor.md) | Canvas editor UI, tools, selection, history, autosave, keyboard shortcuts |
| [dashboard.md](dashboard.md) | Project dashboard, search, create/rename/duplicate/delete, previews |
| [workspace-api.md](workspace-api.md) | `WorkspaceApi` boundary, mock transactions, persistence, revision conflicts |
| [import-export.md](import-export.md) | JSON/PNG/SVG export and JSON import rules |
| [quality-and-runtime.md](quality-and-runtime.md) | Rendering/SSR constraints, runtime behaviour, tests and commands |

## Status

Frontend-only. There is no real backend, authentication, or authorization. All project data is simulated in the browser by a typed mock adapter (see [workspace-api.md](workspace-api.md)). The real service is expected to implement the same operations and document schema.

## Source layout

```
frontend/
  src/routes/                 TanStack Start file-based routes (/ and /projects)
  src/features/workspace/
    model.ts                  Document schema, types, validation, factories
    mock-api.ts               WorkspaceApi interface + browser mock adapter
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
