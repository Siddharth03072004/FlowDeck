import asyncio

import httpx

from app.main import app

def get(path: str) -> httpx.Response:
    async def request() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.get(path)

    return asyncio.run(request())


def test_health_endpoint_returns_ok() -> None:
    response = get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_home_serves_frontend_html() -> None:
    response = get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Hello, world!" in response.text


def test_static_assets_are_served() -> None:
    response = get("/styles.css")

    assert response.status_code == 200
    assert "#032147" in response.text


def test_unknown_path_returns_not_found() -> None:
    response = get("/not-found")

    assert response.status_code == 404
