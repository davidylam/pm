from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

DEFAULT_STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


def create_app(static_dir: Path = DEFAULT_STATIC_DIR) -> FastAPI:
    app = FastAPI(title="Project Management MVP")

    @app.get("/api/hello")
    def hello() -> dict[str, str]:
        return {"message": "hello world"}

    # Mounted last so /api routes take precedence over static files.
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
    return app


app = create_app()
