from fastapi.testclient import TestClient

from app import ai
from app.openrouter import OpenRouterNotConfigured, OpenRouterTimeout


def test_ai_chat_requires_authentication(client: TestClient) -> None:
    response = client.post("/api/ai/chat", json={"message": "What is 2 + 2?"})

    assert response.status_code == 401


def test_ai_chat_returns_provider_reply(signed_in_client: TestClient, monkeypatch) -> None:
    requested: list[str] = []

    async def complete(messages: list[dict[str, str]] | str) -> str:
        requested.append(str(messages))
        return '{"reply":"4","operations":[]}'

    monkeypatch.setattr(ai, "create_chat_completion", complete)
    response = signed_in_client.post(
        "/api/ai/chat", json={"message": "What is 2 + 2?"}
    )

    assert response.status_code == 200
    assert response.json()["reply"] == "4"
    assert response.json()["operations"] == []
    assert "What is 2 + 2?" in requested[0]
    assert "Current board JSON:" in requested[0]


def test_ai_chat_hides_missing_key_and_provider_errors(
    signed_in_client: TestClient, monkeypatch
) -> None:
    async def missing_key(_message: str) -> str:
        raise OpenRouterNotConfigured("secret value must not be returned")

    monkeypatch.setattr(ai, "create_chat_completion", missing_key)
    missing = signed_in_client.post(
        "/api/ai/chat", json={"message": "What is 2 + 2?"}
    )
    assert missing.status_code == 503
    assert missing.json() == {"detail": "AI provider is not configured"}
    assert "secret" not in missing.text.lower()

    async def timed_out(_message: str) -> str:
        raise OpenRouterTimeout("provider detail must not be returned")

    monkeypatch.setattr(ai, "create_chat_completion", timed_out)
    timeout = signed_in_client.post(
        "/api/ai/chat", json={"message": "What is 2 + 2?"}
    )
    assert timeout.status_code == 504
    assert timeout.json() == {"detail": "AI provider timed out"}


def test_ai_chat_hides_provider_failure(signed_in_client: TestClient, monkeypatch) -> None:
    async def unavailable(_message: str) -> str:
        raise ai.OpenRouterError("provider response included secret information")

    monkeypatch.setattr(ai, "create_chat_completion", unavailable)
    response = signed_in_client.post(
        "/api/ai/chat", json={"message": "What is 2 + 2?"}
    )

    assert response.status_code == 502
    assert response.json() == {"detail": "AI provider request failed"}
    assert "secret" not in response.text.lower()


def test_ai_chat_rejects_empty_or_oversized_message(
    signed_in_client: TestClient,
) -> None:
    empty = signed_in_client.post("/api/ai/chat", json={"message": ""})
    whitespace = signed_in_client.post("/api/ai/chat", json={"message": "   "})
    oversized = signed_in_client.post("/api/ai/chat", json={"message": "x" * 4001})

    assert empty.status_code == 422
    assert whitespace.status_code == 422
    assert oversized.status_code == 422


def test_ai_chat_applies_create_edit_and_move_operations(
    signed_in_client: TestClient,
    monkeypatch,
) -> None:
    initial_board = signed_in_client.get("/api/board").json()
    first_card_id = initial_board["columns"][0]["cardIds"][0]

    async def complete(_messages: list[dict[str, str]]) -> str:
        return (
            '{"reply":"Board updated.","operations":[ '
            '{"action":"create","columnId":"col-backlog","title":"AI card","details":"Created by AI"},'
            f'{{"action":"edit","cardId":"{first_card_id}","title":"Updated title","details":"Updated details"}},'
            f'{{"action":"move","cardId":"{first_card_id}","columnId":"col-review"}}'
            ']}'
        )

    monkeypatch.setattr(ai, "create_chat_completion", complete)
    response = signed_in_client.post(
        "/api/ai/chat",
        json={"message": "Update the first card and add a new card"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["reply"] == "Board updated."
    assert len(body["operations"]) == 3
    assert body["board"]["cards"][first_card_id]["title"] == "Updated title"
    assert first_card_id not in next(
        column["cardIds"]
        for column in body["board"]["columns"]
        if column["id"] == "col-backlog"
    )
    assert first_card_id in next(
        column["cardIds"]
        for column in body["board"]["columns"]
        if column["id"] == "col-review"
    )
    assert any(
        card["title"] == "AI card" and card["details"] == "Created by AI"
        for card in body["board"]["cards"].values()
    )


def test_ai_operations_roll_back_as_one_transaction(
    signed_in_client: TestClient,
    monkeypatch,
) -> None:
    async def complete(_messages: list[dict[str, str]]) -> str:
        return (
            '{"reply":"Trying two changes.","operations":[ '
            '{"action":"create","columnId":"col-backlog","title":"Must roll back"},'
            '{"action":"edit","cardId":"00000000-0000-0000-0000-000000000000","title":"No"}'
            ']}'
        )

    monkeypatch.setattr(ai, "create_chat_completion", complete)
    response = signed_in_client.post(
        "/api/ai/chat",
        json={"message": "Create and edit"},
    )

    assert response.status_code == 422
    board = signed_in_client.get("/api/board").json()
    assert not any(card["title"] == "Must roll back" for card in board["cards"].values())


def test_ai_chat_rejects_malformed_structured_provider_output(
    signed_in_client: TestClient,
    monkeypatch,
) -> None:
    async def complete(_messages: list[dict[str, str]]) -> str:
        return "This is not JSON"

    monkeypatch.setattr(ai, "create_chat_completion", complete)
    response = signed_in_client.post(
        "/api/ai/chat",
        json={"message": "Update the board"},
    )

    assert response.status_code == 502
    assert response.json() == {"detail": "AI provider returned invalid structured output"}
