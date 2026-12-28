# Backend

FastAPI app that serves the API under `/api` and the statically built frontend at `/`.

## Layout

- `app/main.py` - `create_app(static_dir, db_path)` factory. Defines the routes, the session check (`current_user_id`), and the DB connection dependency. Mounts `static_dir` at `/` last. `app = create_app()` is what uvicorn runs.
- `app/db.py` - `connect()` (sets `foreign_keys=ON`), `init_db()` (creates schema and seeds demo data in one transaction if the tables are missing)
- `app/schema.sql` - table definitions. Same design as `docs/database.md`.
- `app/seed.py` - demo board and the hardcoded `user` / `password` account. Must match `docs/example-board.json` (tested).
- `app/board.py` - board reads and changes. Every change checks the card or column belongs to the signed-in user (404 otherwise). Card moves keep positions contiguous per column. Write functions do not commit: the caller wraps them in `with conn:`.
- `app/ai.py` - OpenRouter client (`chat()`). Reads `OPENROUTER_API_KEY` from the environment on each call. 503 if unset, 502 if OpenRouter fails. The key is never returned or logged.
- `app/models.py` - request bodies and validation (title and detail length limits from `docs/schema.json`)
- `app/assistant.py` - chat: builds the prompt (system text, board JSON, history, question), asks OpenRouter for a structured reply (`AssistantReply`), and rejects updates that reference unknown cards or columns. `apply_update` applies the operations in one transaction, so any failure rolls back all of them.
- `app/auth.py` - PBKDF2 password hashing, session token generation
- `static/` - frontend build output, copied in by the Docker build. Only `.gitkeep` is committed.
- `tests/` - pytest tests. `conftest.py` gives each test a fresh database in a temp directory and a signed-in client. `test_board.py` also validates responses against `docs/schema.json`.

## API

| Method | Path | Notes |
| --- | --- | --- |
| POST | `/api/login` | `{username, password}`. Sets HttpOnly `pm_session` cookie. |
| POST | `/api/logout` | Ends the session. 204. |
| GET | `/api/board` | Full board document (`schema.json`). |
| PATCH | `/api/columns/{id}` | `{title}` |
| POST | `/api/cards` | `{column_id, title, details?}` |
| PATCH | `/api/cards/{id}` | `{title?, details?}` |
| DELETE | `/api/cards/{id}` | |
| POST | `/api/cards/{id}/move` | `{column_id, index}`. Index past the end puts the card last. |
| POST | `/api/ai/ping` | Asks OpenRouter (`nvidia/nemotron-3.5-super-vl:free`) "What is 2+2?". Returns `{answer}`. Needs sign-in. |
| POST | `/api/chat` | `{message, history}`. Asks the AI for a reply. Any board operations it proposes are applied in one transaction. Returns `{message, board}` with the board after the change. Needs sign-in. |

Every board change returns the full updated board. Errors: 401 not signed in, 404 not found (or not owned), 422 invalid input, 502 OpenRouter failed, 503 `OPENROUTER_API_KEY` not set.

Sessions are held in memory, so restarting the server signs everyone out. Data in SQLite is kept.

## Commands

Run from `backend/`:

```bash
uv sync                      # install dependencies (uses uv.lock)
uv run pytest                # run tests
```

Running the app locally without Docker needs a frontend build in `static/` (`cd frontend && npm run build`, then copy `frontend/out/*` to `backend/static/`). The usual way to run it is `scripts/start.*`. Without `static/` contents the API still works.

Dependencies are managed with uv. Add with `uv add <pkg>`, dev-only with `uv add --dev <pkg>`.

## AI key

The key comes from `OPENROUTER_API_KEY`. Put it in a `.env` file in the project root (gitignored), with the line `OPENROUTER_API_KEY=...`. `scripts/start.*` pass that file to the container with `--env-file`. For a local run without Docker, export the variable first.

The live test runs only when the key is set:

```bash
uv run pytest tests/test_ai.py -k live -s
```
