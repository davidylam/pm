# Backend

FastAPI app that serves the API under `/api` and static files at `/`.

## Layout

- `app/main.py` - FastAPI app, `/api/hello` route, static mount of `static/` at `/`
- `static/` - static files served at `/` (hello-world page for now; replaced by the built frontend in Part 3)
- `tests/` - pytest tests using FastAPI `TestClient`

## Commands

Run from `backend/`:

```bash
uv sync                      # install dependencies (uses uv.lock)
uv run pytest                # run tests
uv run uvicorn app.main:app --reload --port 8000   # run locally
```

Dependencies are managed with uv. Add with `uv add <pkg>`, dev-only with `uv add --dev <pkg>`.
