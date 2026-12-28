import json
import os

import httpx
import pytest

from app import ai


def reply_transport(status: int = 200, body: dict | None = None, captured: list | None = None):
    def handler(request: httpx.Request) -> httpx.Response:
        if captured is not None:
            captured.append(request)
        payload = body if body is not None else {"choices": [{"message": {"content": "4"}}]}
        return httpx.Response(status, json=payload)

    return httpx.MockTransport(handler)


@pytest.fixture
def api_key(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-123")


def test_sends_model_messages_and_key(api_key):
    captured = []
    ai.chat([{"role": "user", "content": "2+2?"}], transport=reply_transport(captured=captured))

    (request,) = captured
    assert str(request.url) == ai.OPENROUTER_URL
    assert request.headers["Authorization"] == "Bearer test-key-123"
    assert json.loads(request.content) == {
        "model": "nvidia/nemotron-3.5-super-vl:free",
        "messages": [{"role": "user", "content": "2+2?"}],
    }


def test_returns_reply_text(api_key):
    assert ai.chat([{"role": "user", "content": "2+2?"}], transport=reply_transport()) == "4"


def test_missing_key_is_a_clear_error(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(ai.AINotConfigured, match="OPENROUTER_API_KEY is not set"):
        ai.chat([{"role": "user", "content": "x"}], transport=reply_transport())


def test_blank_key_counts_as_missing(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "   ")
    with pytest.raises(ai.AINotConfigured):
        ai.chat([{"role": "user", "content": "x"}], transport=reply_transport())


def test_http_error_does_not_leak_the_key(api_key):
    with pytest.raises(ai.AIError) as info:
        ai.chat([{"role": "user", "content": "x"}], transport=reply_transport(status=401))
    assert "HTTP 401" in str(info.value)
    assert "test-key-123" not in str(info.value)


def test_unexpected_body_is_an_error(api_key):
    with pytest.raises(ai.AIError, match="Unexpected response"):
        ai.chat([{"role": "user", "content": "x"}], transport=reply_transport(body={"nope": 1}))


def test_network_error_is_an_ai_error(api_key):
    def handler(request):
        raise httpx.ConnectError("boom", request=request)

    with pytest.raises(ai.AIError, match="Could not reach OpenRouter"):
        ai.chat([{"role": "user", "content": "x"}], transport=httpx.MockTransport(handler))


def test_ping_route_returns_answer(signed_in, monkeypatch):
    monkeypatch.setattr(ai, "chat", lambda messages: "4")
    response = signed_in.post("/api/ai/ping")
    assert response.status_code == 200
    assert response.json() == {"answer": "4"}


def test_ping_route_requires_sign_in(client, monkeypatch):
    monkeypatch.setattr(ai, "chat", lambda messages: "4")
    assert client.post("/api/ai/ping").status_code == 401


def test_ping_route_without_key_returns_503(signed_in, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    response = signed_in.post("/api/ai/ping")
    assert response.status_code == 503
    assert "OPENROUTER_API_KEY" in response.json()["detail"]


@pytest.mark.skipif(not os.environ.get("OPENROUTER_API_KEY"), reason="needs a real OPENROUTER_API_KEY")
def test_live_openrouter_answers_two_plus_two():
    answer = ai.chat([{"role": "user", "content": "What is 2+2? Reply with the number only."}])
    assert "4" in answer
