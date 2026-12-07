# Visual Workspace frontend
- Build a canvas-first desktop editor with a searchable component library, editable system architecture, toolbar, properties inspector, zoom and minimap.
- Add project management, editable starter templates, undo/redo, import/export and mock autosave with browser recovery.
- Keep backend integration behind a typed adapter and use the real FastAPI service through `HttpWorkspaceApi`, with simulated transactions available as a test double.
- Test document validation, the HTTP client, and mock transactions, then verify editing against the running backend in the browser.
