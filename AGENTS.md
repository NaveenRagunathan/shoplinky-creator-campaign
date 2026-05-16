# Repository Guidelines

## Project Structure & Module Organization
`backend/` contains the FastAPI service. Core entrypoints live in `backend/app/main.py` and `backend/app/api/routes.py`; shared config, DB setup, models, schemas, and workflow services sit under `app/core`, `app/db`, `app/models`, `app/schemas`, and `app/services`. Backend tests live in `backend/tests/`.

`frontend/` is a Vite + React + TypeScript app. Feature UI is organized under `frontend/src/features/`, app wiring in `frontend/src/app/`, shared API/types in `frontend/src/lib/`, and global styles in `frontend/src/styles/`. The root `tests/integration/test_plan.md` is planning/documentation, not an automated test suite.

## Build, Test, and Development Commands
Backend:
- `cd backend && python3 -m venv .venv && source .venv/bin/activate && pip install -e .[dev]` installs the API with test dependencies.
- `cd backend && uvicorn app.main:app --reload` starts the API on localhost with auto-reload.
- `cd backend && pytest` runs the backend test suite.

Frontend:
- `cd frontend && npm install` installs the Vite app dependencies.
- `cd frontend && npm run dev` starts the local frontend at `http://localhost:5173`.
- `cd frontend && npm run build` runs TypeScript compilation and produces a production bundle.
- `cd frontend && npm run preview` serves the built frontend locally.

## Coding Style & Naming Conventions
Python uses 4-space indentation, type hints, and snake_case for functions; keep FastAPI route handlers thin and move logic into `app/services`. TypeScript uses 2-space indentation, strict typing, PascalCase for React components, and camelCase for helpers/hooks. Match the existing feature-first layout, e.g. `features/results/ResultsWorkbench.tsx`.

## Testing Guidelines
Use `pytest` for backend coverage. Name tests `test_*.py` and keep them near the behavior they validate in `backend/tests/`. Prefer API-level tests with `fastapi.testclient.TestClient` and seed/database tests that assert observable outcomes. There is no frontend test runner configured yet; if you add one, keep it aligned with the existing `src/features` split.

## Commit & Pull Request Guidelines
This workspace does not include `.git` history, so no repository-specific commit pattern can be inferred. Use short imperative commits such as `Add campaign run status polling` and keep unrelated changes separate. PRs should include a clear summary, affected areas (`backend`, `frontend`, or both), setup or env changes, and screenshots or sample API payloads when UI or contract behavior changes.

## Security & Configuration Tips
Keep secrets in `backend/.env`; required values include `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`, and `DATABASE_URL`. Do not commit `.env`, `backend/shoplinky.db`, `dist/`, `node_modules/`, or virtualenv contents.
