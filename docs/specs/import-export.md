# Import and export

Implemented in `frontend/src/features/workspace/export.ts` and the editor toolbar.

## Export

The Export modal offers three formats for the current project.

| Format | Mechanism | Details |
| --- | --- | --- |
| JSON | `JSON.stringify(doc, null, 2)` into a Blob URL | Preserves the full structured document (nodes, edges, viewport, settings). Filename `<project>.json`. |
| PNG | `html-to-image` `toPng` | Renders `.react-flow__viewport` at `pixelRatio: 2` with the `--canvas` background. Filename `<project>.png`. |
| SVG | `html-to-image` `toSvg` | Same element/options as PNG. Filename `<project>.svg`. |

Image export rules:

- Only the current canvas viewport is captured, not the full diagram bounds.
- Handles (`.react-flow__handle`) and resize controls (`.react-flow__resize-control`) are filtered out.
- Images are rasterised/vectorised from the live DOM, so fonts and visible styles match the canvas at export time.
- If the canvas is not mounted, image export throws "Canvas is not ready." and the UI shows a fallback toast suggesting JSON.
- Export does not mutate or save the document.

## Import

Triggered by the Import JSON button (hidden file input, accepts `.json` / `application/json`).

1. Reject files larger than **5 MB**.
2. Parse JSON and run `validateDocument` (see [data-model.md](data-model.md)).
3. Replace the current document with the validated one, clear selection, and fit the view.
4. Clear the file input so the same file can be chosen again.
5. On any failure show: "Invalid diagram. Choose a valid Visual Workspace JSON file under 5 MB."

Imported documents become the live project document and are autosaved with the next revision. Import is a full-document replace, not a merge.
