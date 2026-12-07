## Instructions
- for backend, use uv for dependency management. a few useful commands:

uv sync
uv add <PACKAGE-NAME>
uv run python <PYTHON-FILE>

- regularly commit code to git 
## Workspace architecture
- Keep the diagram engine in dynamically imported feature modules behind ClientOnly; the canvas must not enter SSR rendering.
- Use a versioned document schema and data-driven component registry; templates and imports remain editable rather than static images.
- Isolate simulated project CRUD and revisioned saves in a typed browser mock adapter; swap this boundary for the owner's REST service later.
- Store browser recovery only in the mock adapter, not in presentation components; this is demo persistence, not a real backend.
