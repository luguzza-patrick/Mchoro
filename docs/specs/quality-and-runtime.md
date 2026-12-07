# Quality, runtime, and tests

## Rendering constraints

- The diagram engine must stay out of SSR: `/` and `/projects` lazy-import their feature module and wrap it in `<ClientOnly>` with a blank canvas fallback. The canvas must never render on the server.
- The app is a TanStack Start app. `src/server.ts` wraps the SSR entry to normalise catastrophic errors (including h3-swallowed 500s) into a rendered error page and to log captured errors.
- `src/start.ts` installs an error middleware and CSRF middleware for server functions. Do not remove it; if a Lovable Cloud/Supabase auth middleware is added, append rather than replace.
- Never add compression in the app or server entry — hosting compresses at the edge, and double encoding garbles responses.
- Do not add TanStack devtools, react, tailwind, tsconfig-paths, or nitro plugins to `vite.config.ts`; `@lovable.dev/vite-tanstack-config` already provides them.

## Error handling

- Route-level `notFoundComponent` and `errorComponent` render friendly 404/500 screens; errors are reported through `reportLovableError`.
- User-facing operation failures (project CRUD, import/export, save) are shown with sonner toasts; detailed errors are logged.
- Parsing storage, import files, and drop payloads is defensive: failures degrade to a toast/ignore rather than crashing the editor.

## Styling and design tokens

- Tailwind 4 plus tokens in `src/styles.css`. `--canvas`, `--node-mint`, `--node-blue`, `--node-amber`, `--node-rose`, borders, and shadows define the workspace theme.
- Components reuse shadcn/Radix primitives from `src/components/ui`; icons come from `lucide-react` only.
- Layout classes (`.workspace`, `.library`, `.inspector`, `.project-card`, `.workspace-modal`, etc.) are shared; new UI should extend them rather than introduce parallel systems.

## Tests

Run from `frontend/`:

```sh
bun install      # or npm i
bun run test     # vitest run
bun run test:watch
bun run lint
bun run build
```

Vitest configuration: jsdom, globals enabled, `src/test/setup.ts` (jest-dom, `scrollTo` and `matchMedia` stubs), tests matched by `src/**/*.{test,spec}.{ts,tsx}`.

Existing coverage (`src/test/`):

| Test | Asserts |
| --- | --- |
| `workspace.test.ts` — documents | Templates validate at schema version 1; duplicate object IDs rejected; edges to missing nodes rejected; unsupported node types rejected. |
| `workspace.test.ts` — transactions | Mock test double: create → save → reopen preserves nodes/edges and logs a PUT with the revision; stale revisions are rejected without overwriting newer saves; duplicate is a deep copy and delete works. |
| `http-api.test.ts` | The real client logs in the demo user, calls the backend base URL, sends the bearer token, handlers saves, records transactions, and surfaces conflict messages. |
| `app-routing.test.tsx` | `/` matches a real page route rather than falling back to not-found (matched without loaders). |

## Definition of done for frontend changes

1. `bun run lint`, `bun run test`, and `bun run build` pass.
2. Schema changes update `model.ts`, `documentSchema`, tests, and these specs; bump `schemaVersion` for breaking changes.
3. New UI is keyboard reachable, labelled, and responsive down to the mobile breakpoint.
4. `WorkspaceApi` behaviour (real client and mock test double) matches these specs, or the docs are updated with the change.
5. Folder-level rules in `frontend/AGENTS.md` are respected (canvas behind `ClientOnly`, persistence isolated behind the adapter, versioned documents, data-driven registry).
