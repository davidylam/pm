import json
import os

import pytest
from fastapi.testclient import TestClient

from app import ai, assistant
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


def test_chat_route_returns_message_and_no_update(signed_in, monkeypatch):
    monkeypatch.setattr(ai, "chat", fake_chat(reply("Five columns.")))
    response = signed_in.post("/api/chat", json={"message": "What columns?"})
    assert response.status_code == 200
    assert response.json() == {"message": "Five columns.", "board_update": None}


def test_chat_route_returns_operations_without_applying_them(signed_in, monkeypatch):
    operations = [{"type": "delete_card", "card_id": "card-1"}]
    monkeypatch.setattr(ai, "chat", fake_chat(reply("Removing it.", operations)))

    response = signed_in.post("/api/chat", json={"message": "Remove the first card"})
    assert response.status_code == 200
    assert response.json()["board_update"] == {"operations": operations}

    board = signed_in.get("/api/board").json()
    assert "card-1" in board["cards"]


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
def test_live_add_card_request_returns_create_operation(signed_in):
    response = signed_in.post("/api/chat", json={"message": "Add a card called Test to Backlog"})
    assert response.status_code == 200
    operations = (response.json()["board_update"] or {}).get("operations", [])
    assert any(op["type"] == "create_card" and op["column_id"] == "col-backlog" for op in operations)
