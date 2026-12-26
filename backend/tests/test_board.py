import sqlite3

from jsonschema import Draft202012Validator

from app.auth import hash_password
from tests.conftest import assert_positions_contiguous, column_cards


def test_get_board_returns_demo_board(signed_in, example_board):
    assert signed_in.get("/api/board").json() == example_board


def test_board_responses_match_schema(signed_in, schema):
    validator = Draft202012Validator(schema)
    board = signed_in.post(
        "/api/cards", json={"column_id": "col-discovery", "title": "New", "details": ""}
    ).json()
    assert list(validator.iter_errors(board)) == []


def test_rename_column(signed_in):
    response = signed_in.patch("/api/columns/col-review", json={"title": "  QA  "})
    assert response.status_code == 200
    columns = {c["id"]: c["title"] for c in response.json()["columns"]}
    assert columns["col-review"] == "QA"


def test_rename_column_rejects_blank_title(signed_in):
    assert signed_in.patch("/api/columns/col-review", json={"title": "   "}).status_code == 422


def test_rename_unknown_column_is_not_found(signed_in):
    assert signed_in.patch("/api/columns/col-nope", json={"title": "x"}).status_code == 404


def test_create_card_appends_to_column(signed_in, db_path):
    board = signed_in.post(
        "/api/cards",
        json={"column_id": "col-review", "title": "Write tests", "details": "Cover routes"},
    ).json()
    review = column_cards(board)["col-review"]
    assert len(review) == 2
    assert review[0] == "card-6"
    new_card = board["cards"][review[1]]
    assert new_card["id"].startswith("card-")
    assert new_card["title"] == "Write tests"
    assert new_card["details"] == "Cover routes"
    assert_positions_contiguous(db_path)


def test_create_card_rejects_blank_title(signed_in):
    response = signed_in.post("/api/cards", json={"column_id": "col-review", "title": ""})
    assert response.status_code == 422


def test_create_card_in_unknown_column_is_not_found(signed_in):
    response = signed_in.post("/api/cards", json={"column_id": "col-nope", "title": "x"})
    assert response.status_code == 404


def test_update_card_title_and_details(signed_in):
    response = signed_in.patch(
        "/api/cards/card-1", json={"title": "Renamed card", "details": "New details"}
    )
    assert response.status_code == 200
    card = response.json()["cards"]["card-1"]
    assert card == {"id": "card-1", "title": "Renamed card", "details": "New details"}


def test_update_card_keeps_fields_not_sent(signed_in):
    board = signed_in.patch("/api/cards/card-1", json={"details": "Only details"}).json()
    assert board["cards"]["card-1"]["title"] == "Align roadmap themes"


def test_delete_card_renumbers_column(signed_in, db_path):
    board = signed_in.delete("/api/cards/card-1").json()
    assert "card-1" not in board["cards"]
    assert column_cards(board)["col-backlog"] == ["card-2"]
    assert_positions_contiguous(db_path)


def test_move_card_to_another_column(signed_in, db_path):
    board = signed_in.post(
        "/api/cards/card-1/move", json={"column_id": "col-review", "index": 0}
    ).json()
    cards = column_cards(board)
    assert cards["col-backlog"] == ["card-2"]
    assert cards["col-review"] == ["card-1", "card-6"]
    assert_positions_contiguous(db_path)


def test_move_card_to_middle_of_column(signed_in, db_path):
    board = signed_in.post(
        "/api/cards/card-7/move", json={"column_id": "col-backlog", "index": 1}
    ).json()
    assert column_cards(board)["col-backlog"] == ["card-1", "card-7", "card-2"]
    assert column_cards(board)["col-done"] == ["card-8"]
    assert_positions_contiguous(db_path)


def test_reorder_within_column(signed_in, db_path):
    board = signed_in.post(
        "/api/cards/card-2/move", json={"column_id": "col-backlog", "index": 0}
    ).json()
    assert column_cards(board)["col-backlog"] == ["card-2", "card-1"]
    assert_positions_contiguous(db_path)


def test_move_index_past_end_places_card_last(signed_in, db_path):
    board = signed_in.post(
        "/api/cards/card-1/move", json={"column_id": "col-done", "index": 99}
    ).json()
    assert column_cards(board)["col-done"] == ["card-7", "card-8", "card-1"]
    assert_positions_contiguous(db_path)


def test_move_to_empty_column(signed_in, db_path):
    board = signed_in.post(
        "/api/cards/card-6/move", json={"column_id": "col-discovery", "index": 0}
    ).json()
    assert column_cards(board)["col-review"] == []
    assert column_cards(board)["col-discovery"] == ["card-6", "card-3"]
    assert_positions_contiguous(db_path)


def test_move_rejects_negative_index(signed_in):
    response = signed_in.post(
        "/api/cards/card-1/move", json={"column_id": "col-done", "index": -1}
    )
    assert response.status_code == 422


def test_move_unknown_card_or_column_is_not_found(signed_in):
    assert (
        signed_in.post("/api/cards/card-99/move", json={"column_id": "col-done", "index": 0})
        .status_code
        == 404
    )
    assert (
        signed_in.post("/api/cards/card-1/move", json={"column_id": "col-nope", "index": 0})
        .status_code
        == 404
    )


def test_delete_unknown_card_is_not_found(signed_in):
    assert signed_in.delete("/api/cards/card-99").status_code == 404


def test_cannot_touch_another_users_board(signed_in, db_path):
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute(
        "INSERT INTO users VALUES ('user-2', 'other', ?, '2026-01-01T00:00:00+00:00')",
        (hash_password("pw"),),
    )
    conn.execute("INSERT INTO boards VALUES ('board-2', 'user-2', '2026-01-01T00:00:00+00:00')")
    conn.execute("INSERT INTO columns VALUES ('col-other', 'board-2', 'Theirs', 0)")
    conn.execute("INSERT INTO cards VALUES ('card-other', 'col-other', 'Private', '', 0)")
    conn.commit()
    conn.close()

    assert signed_in.patch("/api/cards/card-other", json={"title": "x"}).status_code == 404
    assert signed_in.delete("/api/cards/card-other").status_code == 404
    assert (
        signed_in.post("/api/cards/card-other/move", json={"column_id": "col-done", "index": 0})
        .status_code
        == 404
    )
    assert (
        signed_in.post("/api/cards/card-1/move", json={"column_id": "col-other", "index": 0})
        .status_code
        == 404
    )
    assert signed_in.patch("/api/columns/col-other", json={"title": "x"}).status_code == 404
    assert "card-other" not in signed_in.get("/api/board").json()["cards"]
