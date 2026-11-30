import hashlib
import hmac
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AppUser

router = APIRouter(prefix="/api/auth", tags=["auth"])

MVP_USERNAME = "user"
MVP_PASSWORD = "password"
PASSWORD_ITERATIONS = 600_000
USERNAME_MIN_LENGTH = 3
PASSWORD_MIN_LENGTH = 8


class LoginRequest(BaseModel):
    username: str
    password: str


class SignupRequest(BaseModel):
    username: str
    password: str
    confirm_password: str


def normalize_username(username: str) -> str:
    return username.strip().lower()


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("ascii"), PASSWORD_ITERATIONS
    ).hex()
    return f"pbkdf2_sha256${PASSWORD_ITERATIONS}${salt}${digest}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations_text, salt, expected = password_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iterations_text)
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("ascii"), iterations
        ).hex()
        return hmac.compare_digest(actual, expected)
    except (TypeError, ValueError):
        return False


def require_authenticated_user(request: Request) -> str:
    username = request.session.get("username")
    if not isinstance(username, str) or not username.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    return normalize_username(username)


@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(
    credentials: SignupRequest,
    request: Request,
    session: Session = Depends(get_db),
) -> dict[str, str]:
    username = normalize_username(credentials.username)
    if username == MVP_USERNAME:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already registered",
        )
    if not USERNAME_MIN_LENGTH <= len(username) <= 100:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Username must be between {USERNAME_MIN_LENGTH} and 100 characters",
        )
    if len(credentials.password) < PASSWORD_MIN_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Password must be at least {PASSWORD_MIN_LENGTH} characters",
        )
    if credentials.password != credentials.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password confirmation does not match",
        )

    existing = session.scalar(select(AppUser).where(AppUser.username == username))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already registered",
        )

    user = AppUser(username=username, password_hash=hash_password(credentials.password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already registered",
        ) from error

    request.session.clear()
    request.session["username"] = user.username
    return {"username": user.username}


@router.post("/login")
def login(
    credentials: LoginRequest,
    request: Request,
) -> dict[str, str]:
    username = normalize_username(credentials.username)

    if username == MVP_USERNAME:
        if hmac.compare_digest(credentials.username.strip().lower(), MVP_USERNAME) and hmac.compare_digest(
            credentials.password, MVP_PASSWORD
        ):
            request.session.clear()
            request.session["username"] = MVP_USERNAME
            return {"username": MVP_USERNAME}

    override_get_db = getattr(request.app, "dependency_overrides", {}).get(get_db)
    db = override_get_db() if override_get_db is not None else get_db()
    try:
        session = next(db)
        user = session.scalar(select(AppUser).where(AppUser.username == username))
        if user is None or not verify_password(credentials.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password",
            )

        request.session.clear()
        request.session["username"] = user.username
        return {"username": user.username}
    finally:
        db.close()


@router.get("/session")
def get_session(
    username: str = Depends(require_authenticated_user),
) -> dict[str, str]:
    return {"username": username}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request) -> None:
    request.session.clear()
