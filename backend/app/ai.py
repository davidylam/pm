import os

import httpx

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "openai/gpt-oss-120b"


class AIError(Exception):
    pass


class AINotConfigured(AIError):
    pass


def chat(messages: list[dict], transport: httpx.BaseTransport | None = None) -> str:
    """Send messages to OpenRouter and return the reply text."""
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        raise AINotConfigured("OPENROUTER_API_KEY is not set")

    try:
        with httpx.Client(timeout=60, transport=transport) as client:
            response = client.post(
                OPENROUTER_URL,
                headers={"Authorization": f"Bearer {key}"},
                json={"model": MODEL, "messages": messages},
            )
    except httpx.HTTPError as exc:
        raise AIError(f"Could not reach OpenRouter: {type(exc).__name__}") from None

    if response.status_code >= 400:
        raise AIError(f"OpenRouter returned HTTP {response.status_code}")

    try:
        return response.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError, ValueError):
        raise AIError("Unexpected response from OpenRouter") from None
