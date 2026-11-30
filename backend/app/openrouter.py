import os

import httpx

OPENROUTER_CHAT_COMPLETIONS_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODEL = "openrouter/free"
REQUEST_TIMEOUT_SECONDS = 30.0


class OpenRouterError(Exception):
    """A provider error safe to return without exposing response details."""


class OpenRouterNotConfigured(OpenRouterError):
    pass


class OpenRouterTimeout(OpenRouterError):
    pass


async def create_chat_completion(
    message: str | list[dict[str, str]],
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> str:
    api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise OpenRouterNotConfigured

    try:
        async with httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT_SECONDS,
            transport=transport,
        ) as client:
            messages = (
                [{"role": "user", "content": message}]
                if isinstance(message, str)
                else message
            )
            max_tokens = 1024 if isinstance(message, list) else 128
            response = await client.post(
                OPENROUTER_CHAT_COMPLETIONS_URL,
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": OPENROUTER_MODEL,
                    "messages": messages,
                    "max_tokens": max_tokens,
                },
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
    except httpx.TimeoutException as error:
        raise OpenRouterTimeout from error
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as error:
        raise OpenRouterError from error

    if not isinstance(content, str) or not content.strip():
        raise OpenRouterError
    return content.strip()
