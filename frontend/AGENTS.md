## Instructions
- for backend, use uv for dependency management. a few useful commands:

uv sync
uv add <PACKAGE-NAME>
uv run python <PYTHON-FILE>

- regularly commit code to git 
## Workspace architecture
- Keep the diagram engine in dynamically imported feature modules behind ClientOnly; the canvas must not enter SSR rendering.
- Use a versioned document schema and data-driven component registry; templates and imports remain editable rather than static images.
- Keep project CRUD and revisioned saves behind the typed `WorkspaceApi` adapter. The app uses `HttpWorkspaceApi`; `MockWorkspaceApi` is a test double and must not be selected at runtime.
- Keep persistence and recovery concerns inside adapters, not in presentation components. The real client treats the backend as the source of truth.
