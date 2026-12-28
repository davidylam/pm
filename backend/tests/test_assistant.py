import json
import os

import pytest
from fastapi.testclient import TestClient

from app import ai, assistant
from app.board import NotFound, get_board
from app.db import connect
from app.models import ChatTurn
from tests.conftest import column_cards


def reply(message: str = "Done", operations: list | None = None) -> str:
    board_update = None if operations is None else {"operations": operations}
    return json.dumps({"message": message, "board_update": board_update})


def fake_chat(text: str, captured: list | None = None):
    def chat(messages, response_format=None, transport=None):
        if captured is not None:
            captured.append({"messages": messages, "response_format": response_format})
        return text

    return chat


@pytest.fixture
def board(example_board):
    return example_board


def test_build_messages_includes_board_history_and_question(board):
    history = [ChatTurn(role="user", content="Hi"), ChatTurn(role="assistant", content="Hello")]
    messages = assistant.build_messages(board, history, "What is on my board?")

    assert messages[0]["role"] == "system"
    assert '"card-1"' in messages[0]["content"]
    assert "Align roadmap themes" in messages[0]["content"]
    assert messages[1:] == [
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello"},
        {"role": "user", "content": "What is on my board?"},
    ]


def test_request_asks_for_strict_structured_output(monkeypatch, board):
    captured = []
    monkeypatch.setattr(ai, "chat", fake_chat(reply(), captured))
    assistant.ask(board, [], "Hi")

    response_format = captured[0]["response_format"]
    assert response_format["type"] == "json_schema"
    assert response_format["json_schema"]["strict"] is True
    properties = response_format["json_schema"]["schema"]["properties"]
    assert set(properties) == {"message", "board_update"}


def test_reply_without_update(monkeypatch, board):
    monkeypatch.setattr(ai, "chat", fake_chat(reply("Five columns.")))
    result = assistant.ask(board, [], "What columns?")
    assert result.message == "Five columns."
    assert result.board_update is None


def test_valid_update_with_every_operation_type(monkeypatch, board):
    operations = [
        {"type": "create_card", "column_id": "col-backlog", "title": "New", "details": ""},
        {"type": "update_card", "card_id": "card-1", "title": "Renamed", "details": None},
        {"type": "move_card", "card_id": "card-2", "column_id": "col-done", "index": 0},
        {"type": "delete_card", "card_id": "card-3"},
        {"type": "rename_column", "column_id": "col-review", "title": "QA"},
    ]
    monkeypatch.setattr(ai, "chat", fake_chat(reply("Updated.", operations)))

    result = assistant.ask(board, [], "Change things")
    assert [op.type for op in result.board_update.operations] == [
        "create_card",
        "update_card",
        "move_card",
        "delete_card",
        "rename_column",
    ]


@pytest.mark.parametrize(
    "operation, expected",
    [
        ({"type": "create_card", "column_id": "col-nope", "title": "x", "details": ""}, "unknown column"),
        ({"type": "update_card", "card_id": "card-99", "title": "x", "details": None}, "unknown card card-99"),
        ({"type": "move_card", "card_id": "card-1", "column_id": "col-nope", "index": 0}, "unknown column"),
        ({"type": "delete_card", "card_id": "card-99"}, "unknown card card-99"),
        ({"type": "rename_column", "column_id": "col-nope", "title": "x"}, "unknown column"),
        ({"type": "create_card", "column_id": "col-backlog", "title": "   ", "details": ""}, "invalid card title"),
        ({"type": "rename_column", "column_id": "col-review", "title": ""}, "invalid column title"),
        ({"type": "move_card", "card_id": "card-1", "column_id": "col-done", "index": -1}, "negative index"),
    ],
)
def test_bad_references_and_values_reject_the_whole_update(monkeypatch, board, operation, expected):
    good = {"type": "delete_card", "card_id": "card-1"}
    monkeypatch.setattr(ai, "chat", fake_chat(reply("x", [good, operation])))

    with pytest.raises(ai.AIError, match=expected):
        assistant.ask(board, [], "Change things")


def test_invalid_json_is_an_ai_error(monkeypatch, board):
    monkeypatch.setattr(ai, "chat", fake_chat("this is not json"))
    with pytest.raises(ai.AIError, match="not valid"):
        assistant.ask(board, [], "Hi")


def test_unknown_operation_type_is_an_ai_error(monkeypatch, board):
    bad = json.dumps({"message": "x", "board_update": {"operations": [{"type": "explode"}]}})
    monkeypatch.setattr(ai, "chat", fake_chat(bad))
    with pytest.raises(ai.AIError, match="not valid"):
        assistant.ask(board, [], "Hi")


def test_chat_route_returns_message_and_unchanged_board(signed_in, monkeypatch, example_board):
    monkeypatch.setattr(ai, "chat", fake_chat(reply("Five columns.")))
    response = signed_in.post("/api/chat", json={"message": "What columns?"})
    assert response.status_code == 200
    assert response.json() == {"message": "Five columns.", "board": example_board}


def test_chat_route_applies_operations_and_returns_updated_board(signed_in, monkeypatch):
    operations = [{"type": "delete_card", "card_id": "card-1"}]
    monkeypatch.setattr(ai, "chat", fake_chat(reply("Removing it.", operations)))

    response = signed_in.post("/api/chat", json={"message": "Remove the first card"})
    assert response.status_code == 200
    body = response.json()
    assert body["message"] == "Removing it."
    assert "card-1" not in body["board"]["cards"]
    assert "card-1" not in signed_in.get("/api/board").json()["cards"]


def test_chat_route_rejected_update_leaves_board_unchanged(signed_in, monkeypatch, example_board):
    operations = [
        {"type": "delete_card", "card_id": "card-1"},
        {"type": "delete_card", "card_id": "card-99"},
    ]
    monkeypatch.setattr(ai, "chat", fake_chat(reply("Removing.", operations)))

    response = signed_in.post("/api/chat", json={"message": "Remove two cards"})
    assert response.status_code == 502
    assert signed_in.get("/api/board").json() == example_board


def test_apply_update_rolls_back_every_operation_on_failure(db_path, signed_in, example_board):
    # Bypasses validate_update on purpose: the second operation fails in the
    # data layer, so the first one must be rolled back too.
    conn = connect(db_path)
    (user_id,) = conn.execute("SELECT id FROM users WHERE username = 'user'").fetchone()
    update = assistant.BoardUpdate.model_validate(
        {
            "operations": [
                {"type": "delete_card", "card_id": "card-1"},
                {"type": "rename_column", "column_id": "col-nope", "title": "x"},
            ]
        }
    )
    try:
        with pytest.raises(NotFound):
            assistant.apply_update(conn, user_id, update)
        assert get_board(conn, user_id) == example_board
    finally:
        conn.close()


def test_apply_update_applies_each_operation_type(db_path, signed_in):
    conn = connect(db_path)
    (user_id,) = conn.execute("SELECT id FROM users WHERE username = 'user'").fetchone()
    update = assistant.BoardUpdate.model_validate(
        {
            "operations": [
                {"type": "create_card", "column_id": "col-backlog", "title": "New", "details": "d"},
                {"type": "update_card", "card_id": "card-1", "title": "Renamed", "details": None},
                {"type": "move_card", "card_id": "card-2", "column_id": "col-done", "index": 0},
                {"type": "delete_card", "card_id": "card-3"},
                {"type": "rename_column", "column_id": "col-review", "title": "QA"},
            ]
        }
    )
    try:
        assistant.apply_update(conn, user_id, update)
        result = get_board(conn, user_id)
    finally:
        conn.close()

    backlog = result["columns"][0]["cardIds"]
    assert result["cards"]["card-1"]["title"] == "Renamed"
    assert result["cards"]["card-1"]["details"] == "Draft quarterly themes with impact statements and metrics."
    assert "card-3" not in result["cards"]
    assert result["columns"][4]["cardIds"][0] == "card-2"
    assert result["columns"][3]["title"] == "QA"
    assert backlog[0] == "card-1"
    assert result["cards"][backlog[-1]] == {"id": backlog[-1], "title": "New", "details": "d"}


def test_chat_route_sends_history_and_board(signed_in, monkeypatch):
    captured = []
    monkeypatch.setattr(ai, "chat", fake_chat(reply(), captured))
    signed_in.post(
        "/api/chat",
        json={
            "message": "And now?",
            "history": [{"role": "user", "content": "Earlier question"}],
        },
    )
    messages = captured[0]["messages"]
    assert messages[1] == {"role": "user", "content": "Earlier question"}
    assert messages[-1] == {"role": "user", "content": "And now?"}
    assert '"col-backlog"' in messages[0]["content"]


def test_chat_route_requires_sign_in(client, monkeypatch):
    monkeypatch.setattr(ai, "chat", fake_chat(reply()))
    assert client.post("/api/chat", json={"message": "Hi"}).status_code == 401


def test_chat_route_without_key_returns_503(signed_in, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert signed_in.post("/api/chat", json={"message": "Hi"}).status_code == 503


@pytest.mark.parametrize(
    "body",
    [
        {"message": ""},
        {"message": "x" * 2001},
        {"message": "Hi", "history": [{"role": "system", "content": "x"}]},
        {"message": "Hi", "history": [{"role": "user", "content": ""}]},
        {"message": "Hi", "history": [{"role": "user", "content": "x"}] * 51},
    ],
)
def test_chat_route_validates_input(signed_in, monkeypatch, body):
    monkeypatch.setattr(ai, "chat", fake_chat(reply()))
    assert signed_in.post("/api/chat", json=body).status_code == 422


@pytest.mark.skipif(not os.environ.get("OPENROUTER_API_KEY"), reason="needs a real OPENROUTER_API_KEY")
def test_live_add_card_request_creates_card_in_backlog(signed_in):
    response = signed_in.post("/api/chat", json={"message": "Add a card called Test to Backlog"})
    assert response.status_code == 200
    backlog = response.json()["board"]["columns"][0]
    assert backlog["id"] == "col-backlog"
    assert any(response.json()["board"]["cards"][cid]["title"] == "Test" for cid in backlog["cardIds"])
