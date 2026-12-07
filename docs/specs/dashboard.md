# Dashboard specification

`frontend/src/features/workspace/dashboard.tsx`, mounted at `/projects` behind `ClientOnly` + lazy import.

## Purpose

The dashboard is the personal workspace: it lists diagrams, offers starter templates, and provides project management actions.

## Data loading

- On mount, call `workspaceApi.restore()` then `workspaceApi.list()`. The real client reads from the backend; `restore()` is a no-op.
- Projects are shown in the order returned by the backend (newest first; `updatedAt` is displayed but not used for sorting).
- Errors surface as toasts.

## Layout

- **Header** — brand link to `/`, "Personal workspace" label, avatar placeholder.
- **Main** — page title "My diagrams", primary "New diagram" button.
- **Start with a template** — one card per template (name + description); clicking creates a project from that template and opens the editor.
- **Recent diagrams** — count, search box, and a responsive card grid (1/2/3 columns).

## Project cards

Each card shows:

- an SVG preview rendered from the document (`ProjectPreview`; nodes as rounded rectangles with labels, edges as elbow paths);
- the project name (truncated) linking to the editor;
- "Edited <Mon D>" from `updatedAt`;
- actions: Open diagram, Rename, Duplicate, Delete.

## Actions

| Action | Behaviour |
| --- | --- |
| New diagram | Prompt for a name (default "Untitled diagram"); create with an empty document; open the editor. |
| Create from template | Uses the template name and document; opens the editor. |
| Open | Navigate to `/?project=<id>`. |
| Search | Case-insensitive substring match on project name; filters immediately as you type. |
| Rename | Prompt prefilled with the current name; blank input is ignored by the adapter; refreshes the list. |
| Duplicate | Adapter creates a copy named `<name> (copy)`; shows a "Diagram duplicated" toast and refreshes. |
| Delete | Confirmation dialog; deletes and refreshes. |

## Empty state

When there are no projects, the grid is replaced by "Your first diagram starts here" with a New diagram button. (The backend seeds three demo projects, so this appears only after deleting everything.)

## Accessibility

Search input has `aria-label="Search projects"`; icon-only actions have per-project `aria-label`s (Rename/Duplicate/Delete) and titles; cards remain keyboard-navigable through the links and buttons.
