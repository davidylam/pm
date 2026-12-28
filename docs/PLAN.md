# Project Management MVP - Plan

Status: Parts 1-10 complete. Chat sidebar live; real-model check done at the API level.

Conventions for every part:
- Work in small steps; tick each box only when its test passes.
- A part is done only when all its tests pass and all success criteria are met.
- Follow AGENTS.md (no emojis, simple code, root cause before fixes).

## Decisions to confirm

These are proposed defaults. Reply with changes or "approved".

1. **Port:** app served on `http://localhost:8000` (FastAPI serves `/` and `/api/*`).
2. **Frontend build:** Next.js static export (`output: "export"`) to `frontend/out`, copied into the backend image and served by FastAPI.
3. **Docker:** one image, multi-stage. Stage 1 builds the frontend with Node. Stage 2 is `python:3.12-slim` with `uv`, installs the backend, and copies in the static build.
4. **SQLite location:** `data/kanban.db` on the host, mounted into the container at `/app/data`, so data survives container restarts. Created on first start if missing.
5. **Login (Part 4):** client-side gate only, credentials checked in the browser against `user` / `password`, state kept in `sessionStorage`. Replaced by a backend-checked login in Part 6 so the board is per user.
6. **Scripts:** `scripts/start.sh` and `scripts/stop.sh` (Mac/Linux), `scripts/start.ps1` and `scripts/stop.ps1` (Windows). Each builds and runs a container named `pm-mvp`. Stop removes that container only.
7. **OpenRouter key:** the AGENTS.md says `.env` in the project root holds `OPENROUTER_API_KEY`. No `.env` exists in the repo today. The user needs to create it (it is gitignored). Not needed until Part 8.

## Part 1: Plan

Goal: this document, plus `frontend/AGENTS.md`.

- [x] Read AGENTS.md and docs/PLAN.md
- [x] Inspect existing frontend code
- [x] Create `frontend/AGENTS.md` describing the existing frontend
- [x] Write detailed plan for Parts 2-10 in this document
- [x] User reviews and approves this plan

Tests:
- `frontend/AGENTS.md` matches the files in `frontend/src` (manual check of paths and test IDs).

Success criteria:
- User has approved the plan (explicit "approved").

## Part 2: Scaffolding

Goal: Docker runs a FastAPI server at `/` that serves a static "hello world" HTML page and a `GET /api/hello` JSON endpoint. Start and stop scripts work on all three OSes.

Substeps:
- [x] Create `backend/pyproject.toml` (FastAPI, uvicorn) managed by `uv`; add `backend/app/main.py`
- [x] `GET /api/hello` returns `{"message": "hello world"}`
- [x] `GET /` serves `backend/static/index.html` (static hello world page that calls `/api/hello` and shows the result)
- [x] Add `Dockerfile` at project root (uv-based, runs uvicorn on port 8000)
- [x] Add `.dockerignore` (exclude `frontend/node_modules`, `frontend/.next`, `data/`, `.git`)
- [x] Create `scripts/start.sh`, `scripts/stop.sh`, `scripts/start.ps1`, `scripts/stop.ps1`
  - start: check Docker is running, build image, run container `pm-mvp` on 8000 with `data/` mounted, wait for health, print URL
  - stop: stop and remove container `pm-mvp` if it exists
- [x] Update `scripts/AGENTS.md` if needed (it currently only describes the folder)
- [x] Brief README at project root: how to start and stop

Tests:
- Backend unit: `pytest` with FastAPI `TestClient` - `/api/hello` returns 200 and the expected JSON; `/` returns HTML containing "hello world".
- Script smoke test (manual, per OS): start, open `http://localhost:8000`, see hello world and API result, stop, confirm no container left (`docker ps -a`).
- Run start twice: second run replaces the container cleanly, no error.

Success criteria:
- `scripts/start.ps1` (Windows) on a clean machine gives a working page at `http://localhost:8000` in under 3 minutes (first build) and under 20 seconds after.
- `scripts/stop.ps1` leaves no `pm-mvp` container.
- Image runs as a non-root user.
- No secrets baked into the image.

## Part 3: Add in Frontend

Goal: the Next.js Kanban is statically built and served by FastAPI at `/`. Board state is still in memory (no persistence yet).

Substeps:
- [x] Set `output: "export"` in `frontend/next.config.ts` (and `images: { unoptimized: true }` only if needed)
- [x] Copy `frontend/out` into the Docker image and have FastAPI serve it at `/` (replace hello-world page)
- [x] Keep `/api/*` routes ahead of the static mount so the API is not shadowed
- [x] Add a Node build stage to the Dockerfile
- [x] Remove unused starter SVGs from `frontend/public/`
- [x] Update `frontend/AGENTS.md` and `frontend/README.md` for the static build
- [x] Hello-world backend tests from Part 2 still pass; static file serving tests added

Tests:
- Frontend unit (Vitest): existing `kanban.test.ts` and `KanbanBoard.test.tsx` pass; add tests for any new code.
- Frontend e2e (Playwright): point `baseURL` at the running container (`http://localhost:8000`) and keep the existing 3 scenarios (load, add card, drag card).
- Backend unit: `GET /` returns the Kanban HTML; `GET /_next/...` assets return 200; `GET /api/hello` still works; unknown API path returns 404 (not the SPA page).
- Build test: `npm run build` produces `out/index.html` with no errors.

Success criteria:
- Visiting `http://localhost:8000` shows the demo Kanban board with 5 columns and 8 cards.
- Rename, add, delete and drag all work as before.
- All unit, backend, and e2e tests pass.
- Playwright config no longer depends on `next dev` for the container run (separate script for the dev server remains).

## Part 4: Fake User Sign-In

Goal: on first visit to `/`, the user sees a login form. Valid credentials (`user` / `password`) show the board. The user can log out.

Substeps:
- [x] Add `LoginForm` component: username and password inputs, submit button (purple, per brand), inline error for wrong credentials
- [x] Add `auth` helper in `frontend/src/lib/auth.ts`: `login(username, password)`, `logout()`, `isLoggedIn()` backed by `sessionStorage`
- [x] `page.tsx` renders `LoginForm` when logged out, `KanbanBoard` when logged in
- [x] Add a "Log out" button in the board header
- [x] Logged-in state survives a page reload (same tab); closing the tab logs out
- [x] Credentials are hardcoded in one constant, not spread through the code

Tests:
- Unit (Vitest): `auth.ts` returns true only for `user` / `password`; logout clears state.
- Unit (Vitest): `LoginForm` shows error on wrong password, calls onSuccess on right one.
- e2e (Playwright): first visit shows login, not board; wrong password shows error; correct password shows board; reload stays logged in; log out returns to login.

Success criteria:
- A user who has not logged in never sees board content in the DOM.
- All tests pass in the container build.

## Part 5: Database Modeling

Goal: a proposed Kanban schema, saved as JSON, documented in `docs/`, signed off by the user. No code yet.

Substeps:
- [x] Write `docs/database.md`: approach (SQLite, JSON schema file, single board per user for MVP, multi-user ready), entities, relationships, column rename and card move rules, and how the DB file is created
- [x] Write `docs/schema.json`: JSON Schema (draft 2020-12) for the board document returned by the API (columns with renameable titles, cards with title and details). The table definitions, including users, boards and positions, are in `docs/database.md`
- [x] Include one example board document in `docs/schema.json` or a sibling file, matching the demo `initialData`
- [x] Decide and document ordering: integer `position` per column vs. fractional keys (recommend integer, re-numbered on write, simple for MVP)
- [x] User signs off

Proposed entities (for review):
- `users` (id, username, password_hash placeholder, created_at)
- `boards` (id, user_id unique for MVP, created_at)
- `columns` (id, board_id, title, position)
- `cards` (id, board_id, column_id, title, details, position)

Tests:
- Validate example board JSON against `docs/schema.json` with a small script (Python `jsonschema` in a throwaway run, not committed).
- Check the example matches the demo data shape in `frontend/src/lib/kanban.ts` (same 5 column titles, same 8 cards).

Success criteria:
- Schema validates the example and rejects a card with a missing column reference (documented rule; enforced in DB in Part 6).
- User approves the schema.

## Part 6: Backend API and Database

Goal: API routes to read and change the Kanban for a given user. SQLite DB created if missing. Thoroughly unit tested.

Substeps:
- [x] Add SQLite access layer (standard library `sqlite3` or SQLAlchemy Core if it keeps code simpler; decide at start of part)
- [x] `init_db()` creates tables from the approved schema if the file does not exist; runs at app startup
- [x] Seed the `user` account and their board with the demo data on first creation
- [x] Pydantic models for board, column, card, and request bodies
- [x] Routes (all require the signed-in user; user is hardcoded `user` for MVP, passed through a dependency):
  - `GET /api/board` - full board
  - `PATCH /api/columns/{id}` - rename
  - `POST /api/cards` - create (column id, title, details)
  - `PATCH /api/cards/{id}` - edit title/details
  - `DELETE /api/cards/{id}`
  - `PUT /api/board/order` or `POST /api/cards/{id}/move` - move card to column and position
- [x] Backend login route `POST /api/login` (checks `user` / `password`, sets a session cookie) - so Part 4's client-side check is replaced
- [x] Validation errors return 4xx with clear messages; no extra defensive code beyond that
- [x] DB path from env var `DATA_DIR` (default `data/`), so tests use a temp directory

Tests:
- Unit (pytest): `init_db` creates file and tables when missing; does not wipe an existing DB.
- Unit: each route - happy path, not-found, invalid input.
- Unit: move card keeps positions contiguous in both source and target columns.
- Unit: login succeeds for `user` / `password`, fails otherwise, unauthenticated board request returns 401.
- Unit: data persists across app restarts (new app instance, same DB file).

Success criteria:
- `pytest` passes with coverage of every route and the move logic.
- Deleting `data/kanban.db` and restarting recreates it with the demo board.

## Part 7: Frontend Uses the Backend

Goal: the board loads from and saves to the API. Refresh keeps changes.

Substeps:
- [x] `frontend/src/lib/api.ts` - typed fetch wrappers for each route; `credentials: "include"`
- [x] `KanbanBoard` loads `GET /api/board` on mount; shows a loading state and an error state
- [x] Rename, add, edit, delete, and move call the API; optimistic update with rollback on failure
- [x] Replace client-side login from Part 4 with `POST /api/login`; log out calls the backend
- [x] Remove `initialData` from production code path (keep it only in tests if needed)
- [x] Update Playwright tests to use a fresh DB per run (`DATA_DIR` set to a temp dir)

Tests:
- Unit (Vitest): API wrappers with mocked fetch; `KanbanBoard` loading, error, and success states.
- Unit (Vitest): optimistic update rolls back when the API returns an error.
- e2e (Playwright): add card, reload, card still there; rename column, reload, name kept; drag card, reload, position kept; delete card, reload, gone; log in and out with the backend.
- Backend contract test: frontend API types match the Pydantic models (checked by one test that calls each route).

Success criteria:
- Every board change survives a browser reload and a container restart.
- No console errors during the e2e run.
- All unit, backend, and e2e tests pass.

## Part 8: AI Connectivity

Goal: backend calls OpenRouter with model `nvidia/nemotron-3.5-super-vl:free` and gets an answer to "2+2".

Substeps:
- [x] Read `OPENROUTER_API_KEY` from `.env` in the project root (user creates this file; it is gitignored)
- [x] Pass the key into the container at run time (`--env-file .env` in the start scripts). Never bake it into the image
- [x] `backend/app/ai.py` - one function that posts to `https://openrouter.ai/api/v1/chat/completions` with the model and returns the reply text
- [x] Route `POST /api/ai/ping` (or a script) that asks "What is 2+2?" and returns the answer
- [x] Clear error if the key is missing (the only defensive check allowed here)

Tests:
- Unit (pytest): request body is built correctly; HTTP call mocked; missing key gives a clear error.
- Integration (manual, once, with real key): `ping` returns text containing "4". Result recorded in the test report, not committed. PASSED 2026-12-28: `POST /api/ai/ping` in the Docker container returned `{"answer":"4"}`.

Success criteria:
- Real OpenRouter call returns an answer containing "4".
- The key never appears in logs, responses, or the image.

## Part 9: Structured AI Responses with Board Context

Goal: each AI call sends the board JSON, the user's question, and the conversation history. The reply uses Structured Outputs: a message for the user and an optional board update.

Substeps:
- [x] Define Pydantic response model: `message: str`, `board_update: BoardUpdate | None` where `BoardUpdate` is a list of operations (`create_card`, `update_card`, `move_card`, `delete_card`, `rename_column`) rather than a full board, to keep changes precise
- [x] Send `response_format` JSON schema to OpenRouter; confirm the model supports structured outputs on OpenRouter (check model page; fall back to JSON mode plus Pydantic validation if not). Confirmed 2026-12-28 for `nvidia/nemotron-3.5-super-vl:free`: the OpenRouter models list shows `response_format` and `structured_outputs`. Model history: `openai/gpt-oss-120b`, then `openrouter/free` (per-request routing, latency 11-57s), then `z-ai/glm-5.3:free` (HTTP 429 on every call), now `nvidia/nemotron-3.5-super-vl:free` (fixed, free, all live checks pass).
- [x] Build prompt: system instructions, board JSON, conversation history (kept in memory per session for MVP), user question
- [x] `POST /api/chat` accepts `{message, history}` and returns `{message, board}` (Part 10 changed the response from `board_update` to the updated board)
- [x] Do not apply the board update yet (Part 10 applies it); return it so tests can inspect it. Unless simpler to apply in Part 10 only.
- [x] Validate returned operations against the board (unknown card IDs rejected)

Tests:
- Unit (pytest): prompt contains board JSON and history; response parsed into model; invalid JSON or schema mismatch raises a clear error.
- Unit: operation validation rejects unknown card/column IDs.
- Integration (real API, manual or marked test that skips without key): "Add a card called Test to Backlog" returns a `create_card` operation for the Backlog column; "What is on my board?" returns a message and no update. PASSED 2026-12-28 in the Docker container: both as specified, plus 7 more prompts (rename, move, delete, update, multi-create, small talk, follow-up with history), all valid; board unchanged afterwards.
- Tests run with a mock OpenRouter by default; real-call tests are opt-in.

Success criteria:
- At least 5 varied real prompts return valid structured output with no parse errors.
- Operations referencing non-existent IDs are never returned as valid.

## Part 10: Chat Sidebar and Live Board Updates

Goal: a sidebar chat UI. When the AI returns board updates, they are applied to the backend and the board refreshes automatically.

Substeps:
- [x] Backend: apply `board_update` operations transactionally through the Part 6 data layer; return the updated board in the chat response. `POST /api/chat` now returns `{message, board}`; the board write functions no longer commit, and the caller's `with conn:` makes each request or AI reply one transaction.
- [x] Frontend: collapsible right-hand sidebar with message list, input, send button (purple), loading indicator, and error message
- [x] Frontend: keep chat history in component state; send last N messages (N = 20) with each call
- [x] Frontend: when a chat response includes an updated board, replace board state (no page reload)
- [x] Visual design uses brand colours; sidebar does not cover the board on desktop (board shrinks or sidebar overlays on small screens)
- [x] Empty and long-message states handled; no emojis in UI copy

Tests:
- Unit (Vitest): chat component renders messages, disables send while loading, shows errors.
- Unit (Vitest): board refreshes when a chat response contains updates.
- Backend unit: applying each operation type updates the DB and rejects bad IDs atomically (no partial update).
- e2e (Playwright) with a stubbed AI route (`page.route` mocks `/api/chat`): send a message, see reply; mocked update creates a card which appears without reload.
- Manual e2e once with the real model: "Move card 'Align roadmap themes' to Done" moves it and the board refreshes. PASSED 2026-12-28 at the API level in the Docker container (card moved to Done, then moved back). The browser click-through with the real model was not run; the board refresh is covered by the stubbed e2e and unit tests.

Success criteria:
- AI-created, moved, or edited cards show on the board without a reload.
- A failed AI call shows an error and leaves the board unchanged.
- All automated tests pass; manual real-model check recorded.

## Cross-cutting

- **Tests run:** `npm run test:unit`, `npm run test:e2e`, `pytest` (from `backend/`), all in one script or documented command list in the README.
- **Docs to keep current:** `frontend/AGENTS.md`, `backend/AGENTS.md` (create in Part 2), `scripts/AGENTS.md`, `docs/database.md`, `docs/PLAN.md` (tick boxes as work completes).
- **Security (MVP scope):** hardcoded login only; no real secrets in repo or image; session cookie `HttpOnly`.
- **Out of scope for MVP:** multiple boards per user, real user management, deployment outside local Docker.
