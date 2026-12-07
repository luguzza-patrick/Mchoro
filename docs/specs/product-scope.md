# Product scope

## Purpose

Visual Workspace is a canvas-first diagramming app for system architecture, flowcharts, and database schemas. Users build diagrams from a component library, connect and label shapes, and keep projects in a personal workspace.

The frontend is complete and runs against a browser-side mock backend. The mock exists so the product can be demonstrated and the backend contract can be agreed before a real service is written.

## Users and entry points

A single personal workspace is assumed; there is no account system.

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
- Project CRUD with simulated transactions, debounced autosave, and browser recovery.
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

Real login or authorization, server persistence, collaboration or presence, AI features, grouping, advanced layer management, freehand drawing, asset upload, comprehensive UML/ERP symbol sets, and a hosted OpenAPI server. There are no autosave guarantees across devices; recovery is local to one browser.

## Meta and accessibility

- Every route defines its own `title`, description, and Open Graph tags; the root layout supplies charset, viewport, and the shared font.
- Icon-only controls carry `aria-label` and/or `title`.
- Modals use `role="dialog"`, `aria-modal="true"`, and a descriptive `aria-label`; backdrop click and the close button dismiss them (no Escape handler).
- Form fields use associated labels or explicit `aria-label`s.
