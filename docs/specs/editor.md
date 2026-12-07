# Editor specification

`frontend/src/features/workspace/editor.tsx`, mounted at `/` behind `ClientOnly` + lazy import.

## Layout

- **Header** — brand link to `/`, project name button (prompts rename), save status, "Projects" link to `/projects`, avatar placeholder.
- **Toolbar** — Components toggle, Select, Pan, Add text, New diagram, Undo, Redo, Duplicate, Delete, Toggle grid, Templates, Import JSON, Save, Export (opens modal), Properties toggle.
- **Left panel** — searchable component library grouped by category with collapsible sections; each item is clickable and draggable.
- **Canvas** — React Flow with a project title overlay, minimap (145×90, pannable/zoomable), background grid, and zoom controls (−, percentage, +, fit-to-screen).
- **Right panel** — properties inspector for the selected node, edge, or canvas settings.
- **Footer** — object/connection counts, snap state, and an "API" button showing save status that opens the request log.

Panels are responsive: below the mobile breakpoint they collapse and are reopened from the toolbar; the component library is hidden by default on mobile.

## Loading and project binding

1. Call `workspaceApi.restore()` (a no-op for the real client; the server is the source of truth).
2. Resolve the project through the backend: if `?project` is present it is fetched (an unknown ID surfaces an error); otherwise use the first project, or create "Untitled diagram" with an empty document when none exist.
3. Load `document` and `revision` from the project.
4. If `revision > 0`, restore the saved viewport; otherwise `fitView` with 0.22 padding.

While loading, the status reads "Loading". Any failure surfaces a toast.

## Adding and editing shapes

- Clicking a library item, or dropping one onto the canvas, creates a node. Drop payload is `dataTransfer` type `application/workspace` containing `{ kind, label }`; the drop point becomes the node position. Invalid payloads are ignored.
- Click-to-add places the node at the centre of the current viewport and selects it; the tool resets to Select.
- Adding a `note` uses the amber tone; other kinds use `plain`.
- Double-clicking a node prompts for a new label.
- Clicking a node selects it; clicking the pane clears selection. Nodes are movable and resizable (minimum 100×60).
- Delete/Backspace removes selected nodes and their attached edges; it is disabled while typing in form fields.

## Connections

- Dragging between handles creates a `smoothstep` edge with a closed arrowhead.
- Edges are selectable and editable in the inspector: label, routing (`smoothstep` / `straight` / `default`), arrowhead on/off.

## Inspector

With a node selected:

- **Content** — label, description (multi-line).
- **Layout** — X, Y, width, height. Width/height changes below 60 are ignored.
- **Appearance** — fill tone (plain, mint, blue, amber, rose), font size clamped to 8–72, bold toggle.
- **Arrange** — move left/centre horizontally/right (x = 50/450/850), duplicate, delete.

With an edge selected: label, routing, arrowhead, delete connection.

With nothing selected: canvas settings for showing the grid and snapping to grid.

## History and clipboard

- Every mutation snapshots the current document. History holds up to 50 snapshots; making a new change clears the redo stack.
- Undo/redo restores whole documents, including selection state.
- Duplicate offsets copies by +30/+30 and selects the copy; paste offsets by +40/+40.
- Clipboard is an in-memory list of nodes (copied with Ctrl/Cmd+C, pasted with Ctrl/Cmd+V). Edges are not copied.

## Keyboard shortcuts

Active unless focus is in `INPUT`, `TEXTAREA`, `SELECT`, or a content-editable element.

| Shortcut | Action |
| --- | --- |
| Ctrl/Cmd+Z | Undo |
| Ctrl/Cmd+Shift+Z | Redo |
| Ctrl/Cmd+S | Save immediately |
| Ctrl/Cmd+D | Duplicate selection |
| Ctrl/Cmd+C | Copy selected nodes |
| Ctrl/Cmd+V | Paste copied nodes |
| Delete / Backspace | Delete selection |

React Flow's built-in delete key is disabled so the app controls deletion.

## Canvas behaviour

- Zoom range 10%–400%; the displayed percentage tracks the current zoom. Fit-to-screen uses 0.2 padding.
- Snap-to-grid is 10 px and toggleable; the background grid is independently toggleable.
- Select tool enables drag-to-select; pan tool allows left-drag panning. Otherwise left-drag selects and middle/right-drag pans.
- Viewport changes are written into the document (and therefore autosaved).

## Autosave

- Any document change (including selection and viewport changes) marks the status "Unsaved changes" and schedules a save after **700 ms** of inactivity.
- Saves are serialized: each waits for the previous save to settle; a failure does not block later saves.
- Each save increments a local revision counter and sends `PUT /api/v1/projects/{id}/document` to the backend, recording the request in the transaction log.
- Status transitions: `Saved` / `Unsaved changes` → `Saving...` → `Saved` or `Save failed` (with a toast).
- Only the latest save updates the status; earlier resolutions are ignored.
- Ctrl/Cmd+S bypasses the debounce.
- The backend rejects stale revisions with `409`; the failed save surfaces a toast.

## Modals

- **New diagram** — name field (default "Untitled diagram"), creates a blank project and navigates with `?project=<id>` via history replacement.
- **Starter templates** — list of templates; choosing one creates a project pre-filled with that template and fits the view.
- **Export** — JSON, PNG, SVG (see [import-export.md](import-export.md)).
- **API requests** — newest-first list of backend requests (`method`, `/api/v1` path, status), scrollable.
