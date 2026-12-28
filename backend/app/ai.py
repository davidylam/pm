import os

import httpx

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "nvidia/nemotron-3.5-super-vl:free"


class AIError(Exception):
    pass


class AINotConfigured(AIError):
    pass


def chat(
    messages: list[dict],
    response_format: dict | None = None,
    transport: httpx.BaseTransport | None = None,
) -> str:
    """Send messages to OpenRouter and return the reply text."""
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        raise AINotConfigured("OPENROUTER_API_KEY is not set")

    payload = {"model": MODEL, "messages": messages}
    if response_format is not None:
        payload["response_format"] = response_format

    try:
        with httpx.Client(timeout=60, transport=transport) as client:
            response = client.post(
                OPENROUTER_URL,
                headers={"Authorization": f"Bearer {key}"},
                json=payload,
            )
    except httpx.HTTPError as exc:
        raise AIError(f"Could not reach OpenRouter: {type(exc).__name__}") from None

    if response.status_code >= 400:
        raise AIError(f"OpenRouter returned HTTP {response.status_code}")

    try:
        return response.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError, ValueError):
        raise AIError("Unexpected response from OpenRouter") from None
