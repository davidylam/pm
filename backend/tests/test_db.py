from app.main import create_app
from fastapi.testclient import TestClient

from tests.conftest import column_cards


def test_creates_database_and_demo_board_when_missing(client, db_path, example_board, signed_in):
    assert db_path.exists()
    board = signed_in.get("/api/board").json()
    assert board == example_board


def test_existing_database_is_not_reset(db_path, static_dir, signed_in):
    signed_in.patch("/api/columns/col-backlog", json={"title": "Renamed"})
    signed_in.post(
        "/api/cards", json={"column_id": "col-review", "title": "Persisted", "details": "x"}
    )

    with TestClient(create_app(static_dir=static_dir, db_path=db_path)) as restarted:
        restarted.post("/api/login", json={"username": "user", "password": "password"})
        board = restarted.get("/api/board").json()

    assert board["columns"][0]["title"] == "Renamed"
    titles = [card["title"] for card in board["cards"].values()]
    assert "Persisted" in titles


def test_deleted_database_is_recreated_with_demo_board(
    db_path, static_dir, example_board
):
    with TestClient(create_app(static_dir=static_dir, db_path=db_path)) as first:
        first.post("/api/login", json={"username": "user", "password": "password"})
        first.patch("/api/columns/col-done", json={"title": "Gone"})

    db_path.unlink()

    with TestClient(create_app(static_dir=static_dir, db_path=db_path)) as second:
        second.post("/api/login", json={"username": "user", "password": "password"})
        board = second.get("/api/board").json()

    assert board == example_board
    assert column_cards(board)["col-done"] == ["card-7", "card-8"]
