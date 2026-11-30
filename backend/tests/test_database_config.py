import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.database import DatabaseNotConfigured, database_url_from_environment, get_db, get_engine
from app.main import app


def test_database_url_defaults_to_psycopg_and_requires_ssl(monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@db.example:5432/project")

    url = database_url_from_environment()

    assert url.drivername == "postgresql+psycopg"
    assert url.query["sslmode"] == "require"


def test_session_pooler_options_are_preserved(monkeypatch) -> None:
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql://user.pool:pass@pool.example:6543/project?sslmode=verify-full",
    )

    url = database_url_from_environment()

    assert url.drivername == "postgresql+psycopg"
    assert url.port == 6543
    assert url.username == "user.pool"
    assert url.query["sslmode"] == "verify-full"


def test_explicit_psycopg_url_gets_ssl_and_unknown_drivers_are_rejected(monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:pass@db.example/project")
    assert database_url_from_environment().query["sslmode"] == "require"

    monkeypatch.setenv(
        "DATABASE_URL", "postgresql+psycopg://user:pass@db.example/project?sslmode=disable"
    )
    with pytest.raises(ValueError, match="must use SSL"):
        database_url_from_environment()

    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg2://user:pass@db.example/project")
    with pytest.raises(ValueError, match="Psycopg 3"):
        database_url_from_environment()

    monkeypatch.setenv("DATABASE_URL", "mysql://user:pass@db.example/project")
    with pytest.raises(ValueError, match="Psycopg 3"):
        database_url_from_environment()


def test_database_url_rejects_missing_url_and_disabled_ssl(monkeypatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(DatabaseNotConfigured):
        database_url_from_environment()

    monkeypatch.setenv(
        "DATABASE_URL", "postgresql://user:pass@db.example/project?sslmode=disable"
    )
    with pytest.raises(ValueError, match="must use SSL"):
        database_url_from_environment()


def test_authenticated_board_request_reports_missing_database_configuration(monkeypatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    get_engine.cache_clear()
    try:
        with TestClient(app) as client:
            login = client.post(
                "/api/auth/login", json={"username": "user", "password": "password"}
            )
            assert login.status_code == 200

            response = client.get("/api/board")

        assert response.status_code == 503
        assert response.json() == {"detail": "Database is not configured correctly"}
    finally:
        get_engine.cache_clear()


def test_database_dependency_closes_and_rolls_back_session(monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "sqlite+pysqlite://")
    get_engine.cache_clear()
    engine = get_engine()
    dependency = get_db()
    session = next(dependency)
    assert session.execute(text("SELECT 1")).scalar_one() == 1

    with pytest.raises(RuntimeError, match="request failed"):
        dependency.throw(RuntimeError("request failed"))

    assert session.is_active
    engine.dispose()
    get_engine.cache_clear()
