import asyncio
import os
from collections.abc import Awaitable, Callable
from http.cookies import SimpleCookie

import httpx
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import get_db
from app.models import Base


async def with_client(
    action: Callable[[httpx.AsyncClient], Awaitable[None]],
) -> None:
    os.environ["DATABASE_URL"] = "sqlite+pysqlite://"
    from app.database import get_engine
    get_engine.cache_clear()
    transport = httpx.ASGITransport(app=app)
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db():
        with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    async with httpx.AsyncClient(
        transport=transport, base_url="http://test"
    ) as client:
        try:
            await action(client)
        finally:
            app.dependency_overrides.clear()
            Base.metadata.drop_all(engine)
            engine.dispose()


def test_valid_login_sets_a_refresh_persistent_http_only_cookie() -> None:
    async def exercise(client: httpx.AsyncClient) -> None:
        response = await client.post(
            "/api/auth/login",
            json={"username": "user", "password": "password"},
        )
        assert response.status_code == 200
        assert response.json() == {"username": "user"}
        cookie = response.headers["set-cookie"].lower()
        assert "httponly" in cookie
        assert "samesite=lax" in cookie
        assert "max-age=604800" in cookie

        refreshed_session = await client.get("/api/auth/session")
        assert refreshed_session.status_code == 200
        assert refreshed_session.json() == {"username": "user"}

    asyncio.run(with_client(exercise))


def test_invalid_credentials_are_rejected() -> None:
    async def exercise(client: httpx.AsyncClient) -> None:
        for credentials in (
            {"username": "wrong", "password": "password"},
            {"username": "user", "password": "wrong"},
        ):
            response = await client.post("/api/auth/login", json=credentials)
            assert response.status_code == 401

    asyncio.run(with_client(exercise))


def test_signup_creates_an_independent_account_and_rejects_duplicates() -> None:
    async def exercise(client: httpx.AsyncClient) -> None:
        signup = await client.post(
            "/api/auth/signup",
            json={
                "username": "Alice",
                "password": "strong-pass",
                "confirm_password": "strong-pass",
            },
        )
        assert signup.status_code == 201
        assert signup.json() == {"username": "alice"}

        session = await client.get("/api/auth/session")
        assert session.status_code == 200
        assert session.json() == {"username": "alice"}

        await client.post("/api/auth/logout")
        duplicate = await client.post(
            "/api/auth/signup",
            json={
                "username": "alice",
                "password": "another-pass",
                "confirm_password": "another-pass",
            },
        )
        assert duplicate.status_code == 409

        login = await client.post(
            "/api/auth/login",
            json={"username": "ALICE", "password": "strong-pass"},
        )
        assert login.status_code == 200
        assert login.json() == {"username": "alice"}

    asyncio.run(with_client(exercise))


def test_signup_validates_username_password_and_confirmation() -> None:
    async def exercise(client: httpx.AsyncClient) -> None:
        for payload in (
            {"username": "ab", "password": "strong-pass", "confirm_password": "strong-pass"},
            {"username": "alice", "password": "short", "confirm_password": "short"},
            {"username": "alice", "password": "strong-pass", "confirm_password": "different"},
        ):
            response = await client.post("/api/auth/signup", json=payload)
            assert response.status_code == 422

    asyncio.run(with_client(exercise))


def test_session_endpoint_rejects_missing_or_tampered_cookie() -> None:
    async def exercise(client: httpx.AsyncClient) -> None:
        missing = await client.get("/api/auth/session")
        assert missing.status_code == 401

        client.cookies.set("pm_session", "invalid-signature")
        tampered = await client.get("/api/auth/session")
        assert tampered.status_code == 401

    asyncio.run(with_client(exercise))


def test_logout_clears_the_cookie_and_rejects_the_next_request() -> None:
    async def exercise(client: httpx.AsyncClient) -> None:
        await client.post(
            "/api/auth/login",
            json={"username": "user", "password": "password"},
        )

        response = await client.post("/api/auth/logout")
        assert response.status_code == 204
        deleted_cookie = SimpleCookie()
        deleted_cookie.load(response.headers["set-cookie"])
        assert deleted_cookie["pm_session"].value == "null"
        assert deleted_cookie["pm_session"]["expires"]

        after_logout = await client.get("/api/auth/session")
        assert after_logout.status_code == 401

    asyncio.run(with_client(exercise))
