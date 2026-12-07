# Sketchflow Transaction Studio

So I want to create an app for this and I want you to help me create the front end but currently I'm also thinking of the back end so put in some mock data and transactions in the back end but I'm going to do the back end myself.

This project was built with [Lovable](https://lovable.dev).

## Build with Lovable

Continue developing this project in the [Lovable editor](https://lovable.dev/projects/69214562-268a-4f08-81ec-805299e42400).

- **Ship faster**: describe what you want to build and Lovable handles the code.
- **Stay in sync**: every change made in Lovable is committed straight to this repository.
- **Full ownership**: this code is yours. Push to `main` on GitHub and your changes sync back into Lovable, ready for your next prompt.

## Documentation

Frontend specifications live in [`docs/specs`](../docs/specs/README.md): product scope, data model, editor, dashboard, API boundary, import/export, and quality/runtime notes.

## Development

Prefer working locally? You need Node.js and npm — [install with nvm](https://github.com/nvm-sh/nvm#installing-and-updating).

```sh
git clone <this-repository-url>
cd <repository-name>
npm i
npm run dev
```

## Ports

| Service | URL | Port |
| --- | --- | --- |
| Frontend (Vite dev server) | <http://localhost:8080> | 8080 |
| Backend (FastAPI) | <http://127.0.0.1:8091> | 8091 |

## Backend connection

The workspace API adapter talks to the FastAPI backend on port **8091** by default
(`http://127.0.0.1:8091/api/v1`). Start it in a second terminal:

```sh
cd ../backend
make dev
```

The adapter signs in the seeded demo account automatically until a login screen
exists. Override the connection with `VITE_API_BASE_URL`, or set
`VITE_USE_MOCK_API=true` to use the browser-only mock. See
[`.env.example`](./.env.example).
