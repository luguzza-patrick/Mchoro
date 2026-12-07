# Product scope

## Purpose

Visual Workspace is a canvas-first diagramming app for system architecture, flowcharts, and database schemas. Users build diagrams from a component library, connect and label shapes, and keep projects in a personal workspace.

The frontend runs against the real FastAPI backend in [`backend/`](../../backend). Requests use the documented `/api/v1` contract; a typed mock adapter remains available as a test double.

## Users and entry points

A single seeded demo workspace is assumed; there is no login or account-management UI yet.

| Route | Screen | Purpose |
| --- | --- | --- |
| `/` | Editor | Open a specific project via `?project=<id>`, otherwise the most recent project. If none exist, create "Untitled diagram". |
| `/projects` | Dashboard | List, search, open, rename, duplicate, delete projects; create from blank or template. |

Both screens are client-only and lazily loaded (the canvas never renders during SSR).

## Functional scope

- Editable, structured diagrams — not static images.
- Component library with 4 categories and search.
- Drag-and-drop or click to add shapes onto the canvas.
- Connect shapes with labelled, routed edges.
- Edit labels, descriptions, fill tone, font size, weight, position, and size.
- Pan, zoom (10%–400%), minimap, grid, and 10 px snapping.
- Undo/redo, copy/paste, duplicate, delete.
- Three starter templates: system architecture, approval workflow, database schema.
- Server-backed project CRUD with debounced autosave, revision conflicts, and an in-app request log.
- Import a diagram from JSON; export JSON, PNG, or SVG.

## Stack

| Concern | Technology |
| --- | --- |
| UI | React 19, TypeScript 5.8, Tailwind CSS 4, shadcn/Radix primitives, lucide-react icons |
| Routing / SSR | TanStack Start + TanStack Router 1.170, TanStack Query 5 |
| Canvas | React Flow 12 (`@xyflow/react`, MIT) |
| Validation | Zod 4 |
| Notifications | sonner |
| Export | `html-to-image` |
| Build / test | Vite 8, Vitest 4, jsdom, Testing Library; package manager bun (npm-compatible scripts) |

## Non-goals (not implemented)

A login/registration screen, user management or authorization UI, collaboration or presence, AI features, grouping, advanced layer management, freehand drawing, asset upload, comprehensive UML/ERP symbol sets, and a hosted OpenAPI server.

## Meta and accessibility

- Every route defines its own `title`, description, and Open Graph tags; the root layout supplies charset, viewport, and the shared font.
- Icon-only controls carry `aria-label` and/or `title`.
- Modals use `role="dialog"`, `aria-modal="true"`, and a descriptive `aria-label`; backdrop click and the close button dismiss them (no Escape handler).
- Form fields use associated labels or explicit `aria-label`s.
