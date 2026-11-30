import pytest

from app.main import get_session_secret


def test_production_requires_a_configured_session_secret(monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("SESSION_SECRET", raising=False)

    with pytest.raises(RuntimeError, match="SESSION_SECRET must be configured in production"):
        get_session_secret()


def test_configured_production_secret_is_stable(monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SESSION_SECRET", "a-stable-production-secret")

    first_start = get_session_secret()
    simulated_restart = get_session_secret()

    assert first_start == simulated_restart == "a-stable-production-secret"


def test_non_production_can_generate_a_development_secret(monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.delenv("SESSION_SECRET", raising=False)

    assert get_session_secret()
