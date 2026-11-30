import os

import pytest
from fastapi.testclient import TestClient


pytestmark = [
    pytest.mark.openrouter,
    pytest.mark.skipif(
        os.environ.get("RUN_OPENROUTER_SMOKE") != "1",
        reason="Set RUN_OPENROUTER_SMOKE=1 to call the configured OpenRouter API",
    ),
]


def test_openrouter_answers_diagnostic_question(signed_in_client: TestClient) -> None:
    response = signed_in_client.post(
        "/api/ai/chat",
        json={
            "message": "What is 2 + 2? Reply with the answer.",
            "history": [
                {"role": "assistant", "content": "Ready to answer board questions."}
            ],
        },
    )

    assert response.status_code == 200, "OpenRouter diagnostic request failed"
    assert "4" in response.json()["reply"]
    assert response.json()["operations"] == []
