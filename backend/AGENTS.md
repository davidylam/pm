# Backend

FastAPI app that serves the API under `/api` and the statically built frontend at `/`.

## Layout

- `app/main.py` - `create_app(static_dir)` factory. Defines `/api/hello` and mounts `static_dir` at `/` (after the API routes). `app = create_app()` uses `static/`.
- `static/` - the frontend build output. Populated by the Docker build (copied from `frontend/out`). Only a `.gitkeep` is committed.
- `tests/` - pytest tests using FastAPI `TestClient`. They use a temporary fake static directory, so no frontend build is needed.

## Commands

Run from `backend/`:

```bash
uv sync                      # install dependencies (uses uv.lock)
uv run pytest                # run tests
```

Running the app locally without Docker needs a frontend build in `static/` (`cd frontend && npm run build`, then copy `frontend/out/*` to `backend/static/`). The usual way to run it is `scripts/start.*`.

Dependencies are managed with uv. Add with `uv add <pkg>`, dev-only with `uv add --dev <pkg>`.
