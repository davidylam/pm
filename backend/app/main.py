import os
import sqlite3
from collections.abc import Iterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app import ai, assistant, board
from app.auth import SESSION_COOKIE, new_session_token, verify_password
from app.db import connect, init_db
from app.models import CardCreate, CardMove, CardUpdate, ChatRequest, ColumnUpdate, LoginRequest

DEFAULT_STATIC_DIR = Path(os.environ.get("STATIC_DIR", Path(__file__).resolve().parent.parent / "static"))
DEFAULT_DB_PATH = Path(os.environ.get("DATA_DIR", "data")) / "kanban.db"


def get_db(request: Request) -> Iterator[sqlite3.Connection]:
    conn = connect(request.app.state.db_path)
    try:
        yield conn
    finally:
        conn.close()


def current_user_id(request: Request) -> str:
    token = request.cookies.get(SESSION_COOKIE)
    user_id = request.app.state.sessions.get(token) if token else None
    if user_id is None:
        raise HTTPException(status_code=401, detail="Not signed in")
    return user_id


Db = Annotated[sqlite3.Connection, Depends(get_db)]
UserId = Annotated[str, Depends(current_user_id)]


def create_app(
    static_dir: Path = DEFAULT_STATIC_DIR, db_path: Path = DEFAULT_DB_PATH
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        init_db(app.state.db_path)
        yield

    app = FastAPI(title="Project Management MVP", lifespan=lifespan)
    app.state.db_path = db_path
    app.state.sessions = {}

    @app.exception_handler(board.NotFound)
    def not_found(_request: Request, exc: board.NotFound) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(ai.AINotConfigured)
    def ai_not_configured(_request: Request, exc: ai.AINotConfigured) -> JSONResponse:
        return JSONResponse(status_code=503, content={"detail": str(exc)})

    @app.exception_handler(ai.AIError)
    def ai_error(_request: Request, exc: ai.AIError) -> JSONResponse:
        return JSONResponse(status_code=502, content={"detail": str(exc)})

    @app.get("/api/hello")
    def hello() -> dict[str, str]:
        return {"message": "hello world"}

    @app.post("/api/login")
    def login(body: LoginRequest, request: Request, response: Response, conn: Db) -> dict:
        row = conn.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (body.username,),
        ).fetchone()
        if row is None or not verify_password(body.password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid username or password")
        token = new_session_token()
        request.app.state.sessions[token] = row["id"]
        response.set_cookie(SESSION_COOKIE, token, httponly=True, samesite="lax", path="/")
        return {"username": row["username"]}

    @app.post("/api/logout", status_code=204)
    def logout(request: Request, response: Response) -> None:
        token = request.cookies.get(SESSION_COOKIE)
        request.app.state.sessions.pop(token, None)
        response.delete_cookie(SESSION_COOKIE, path="/")

    @app.get("/api/board")
    def get_board(user_id: UserId, conn: Db) -> dict:
        return board.get_board(conn, user_id)

    @app.patch("/api/columns/{column_id}")
    def rename_column(column_id: str, body: ColumnUpdate, user_id: UserId, conn: Db) -> dict:
        with conn:
            board.rename_column(conn, user_id, column_id, body.title)
        return board.get_board(conn, user_id)

    @app.post("/api/cards")
    def create_card(body: CardCreate, user_id: UserId, conn: Db) -> dict:
        with conn:
            board.create_card(conn, user_id, body.column_id, body.title, body.details)
        return board.get_board(conn, user_id)

    @app.patch("/api/cards/{card_id}")
    def update_card(card_id: str, body: CardUpdate, user_id: UserId, conn: Db) -> dict:
        with conn:
            board.update_card(conn, user_id, card_id, body.title, body.details)
        return board.get_board(conn, user_id)

    @app.delete("/api/cards/{card_id}")
    def delete_card(card_id: str, user_id: UserId, conn: Db) -> dict:
        with conn:
            board.delete_card(conn, user_id, card_id)
        return board.get_board(conn, user_id)

    @app.post("/api/cards/{card_id}/move")
    def move_card(card_id: str, body: CardMove, user_id: UserId, conn: Db) -> dict:
        with conn:
            board.move_card(conn, user_id, card_id, body.column_id, body.index)
        return board.get_board(conn, user_id)

    @app.post("/api/ai/ping")
    def ai_ping(user_id: UserId) -> dict[str, str]:
        answer = ai.chat([{"role": "user", "content": "What is 2+2? Reply with the number only."}])
        return {"answer": answer}

    @app.post("/api/chat")
    def chat(body: ChatRequest, user_id: UserId, conn: Db) -> dict:
        current = board.get_board(conn, user_id)
        reply = assistant.ask(current, body.history, body.message)
        if reply.board_update is not None:
            assistant.apply_update(conn, user_id, reply.board_update)
            current = board.get_board(conn, user_id)
        return {"message": reply.message, "board": current}

    # Mounted last so /api routes take precedence over static files.
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
    return app


app = create_app()
