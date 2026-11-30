import os
import secrets
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.auth import router as auth_router
from app.board import router as board_router
from app.ai import router as ai_router

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


def get_session_secret() -> str:
    configured_secret = os.environ.get("SESSION_SECRET", "").strip()
    app_environment = os.environ.get("APP_ENV", "development").strip().lower()
    if app_environment == "production" and not configured_secret:
        raise RuntimeError("SESSION_SECRET must be configured in production")
    return configured_secret or secrets.token_urlsafe(32)


app = FastAPI(title="Project Management MVP API")
app.add_middleware(
    SessionMiddleware,
    secret_key=get_session_secret(),
    session_cookie="pm_session",
    max_age=7 * 24 * 60 * 60,
    same_site="lax",
    https_only=False,
)

app.include_router(auth_router)
app.include_router(board_router)
app.include_router(ai_router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="frontend")
