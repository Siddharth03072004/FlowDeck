from collections.abc import Iterator
from functools import lru_cache
import os

from fastapi import HTTPException, status
from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import Session


class DatabaseNotConfigured(RuntimeError):
    pass


def database_url_from_environment() -> URL:
    raw_url = os.environ.get("DATABASE_URL", "").strip()
    if not raw_url:
        raise DatabaseNotConfigured("DATABASE_URL is not configured")

    url = make_url(raw_url)
    if url.drivername in {"postgres", "postgresql"}:
        url = url.set(drivername="postgresql+psycopg")
        sslmode = url.query.get("sslmode")
        if sslmode == "disable":
            raise ValueError("DATABASE_URL must use SSL")
        if sslmode is None:
            url = url.update_query_dict({"sslmode": "require"})
    elif url.drivername == "postgresql+psycopg":
        sslmode = url.query.get("sslmode")
        if sslmode == "disable":
            raise ValueError("DATABASE_URL must use SSL")
        if sslmode is None:
            url = url.update_query_dict({"sslmode": "require"})
    elif not url.drivername.startswith("sqlite"):
        raise ValueError("DATABASE_URL must use PostgreSQL with Psycopg 3 or SQLite")

    return url


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    return create_engine(database_url_from_environment(), pool_pre_ping=True)


def get_db() -> Iterator[Session]:
    try:
        session = Session(get_engine())
    except (DatabaseNotConfigured, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not configured correctly",
        ) from error
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
