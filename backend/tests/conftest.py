import json
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app

DOCS = Path(__file__).resolve().parents[2] / "docs"


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "kanban.db"


@pytest.fixture
def static_dir(tmp_path: Path) -> Path:
    directory = tmp_path / "static"
    directory.mkdir()
    (directory / "index.html").write_text("<html>Kanban Studio</html>")
    return directory


@pytest.fixture
def client(db_path: Path, static_dir: Path):
    with TestClient(create_app(static_dir=static_dir, db_path=db_path)) as test_client:
        yield test_client


@pytest.fixture
def signed_in(client: TestClient) -> TestClient:
    response = client.post("/api/login", json={"username": "user", "password": "password"})
    assert response.status_code == 200
    return client


@pytest.fixture
def example_board() -> dict:
    return json.loads((DOCS / "example-board.json").read_text(encoding="utf-8"))


@pytest.fixture
def schema() -> dict:
    return json.loads((DOCS / "schema.json").read_text(encoding="utf-8"))


def column_cards(board: dict) -> dict[str, list[str]]:
    return {column["id"]: column["cardIds"] for column in board["columns"]}


def assert_positions_contiguous(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    try:
        for (column_id,) in conn.execute("SELECT id FROM columns").fetchall():
            positions = [
                row[0]
                for row in conn.execute(
                    "SELECT position FROM cards WHERE column_id = ? ORDER BY position",
                    (column_id,),
                ).fetchall()
            ]
            assert positions == list(range(len(positions))), (column_id, positions)
    finally:
        conn.close()
