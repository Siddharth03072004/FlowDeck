import asyncio

import httpx
import pytest

from app.openrouter import (
    OPENROUTER_CHAT_COMPLETIONS_URL,
    OPENROUTER_MODEL,
    OpenRouterError,
    OpenRouterNotConfigured,
    OpenRouterTimeout,
    create_chat_completion,
)


def test_request_uses_openrouter_free_and_parses_reply(monkeypatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-server-key")

    def respond(request: httpx.Request) -> httpx.Response:
        assert request.url == OPENROUTER_CHAT_COMPLETIONS_URL
        assert request.headers["Authorization"] == "Bearer test-server-key"
        assert request.read() == (
            b'{"model":"openrouter/free","messages":[{"role":"user",'
            b'"content":"What is 2 + 2?"}],"max_tokens":128}'
        )
        return httpx.Response(200, json={"choices": [{"message": {"content": "  4  "}}]})

    result = asyncio.run(
        create_chat_completion(
            "What is 2 + 2?",
            transport=httpx.MockTransport(respond),
        )
    )

    assert OPENROUTER_MODEL == "openrouter/free"
    assert result == "4"


def test_missing_api_key_is_reported_without_request(monkeypatch) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    with pytest.raises(OpenRouterNotConfigured):
        asyncio.run(create_chat_completion("What is 2 + 2?"))


def test_context_messages_are_sent_for_structured_chat(monkeypatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-server-key")
    messages = [
        {"role": "system", "content": "Return JSON"},
        {"role": "user", "content": "Move the card"},
    ]

    def respond(request: httpx.Request) -> httpx.Response:
        assert request.read().find(b'"max_tokens":1024') != -1
        assert b'"role":"system"' in request.read()
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": '{"reply":"Done","operations":[]}'}}]},
        )

    result = asyncio.run(
        create_chat_completion(messages, transport=httpx.MockTransport(respond))
    )

    assert result == '{"reply":"Done","operations":[]}'


def test_timeout_is_mapped_to_a_safe_provider_error(monkeypatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-server-key")

    def timeout(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("provider detail")

    with pytest.raises(OpenRouterTimeout) as error:
        asyncio.run(
            create_chat_completion(
                "What is 2 + 2?",
                transport=httpx.MockTransport(timeout),
            )
        )

    assert str(error.value) == ""


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(503, text="provider detail"),
        httpx.Response(200, json={"choices": []}),
        httpx.Response(200, json={"choices": [{"message": {"content": None}}]}),
    ],
)
def test_provider_failures_and_malformed_responses_are_sanitized(
    monkeypatch, response: httpx.Response
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-server-key")

    with pytest.raises(OpenRouterError) as error:
        asyncio.run(
            create_chat_completion(
                "What is 2 + 2?",
                transport=httpx.MockTransport(lambda _request: response),
            )
        )

    assert str(error.value) == ""
