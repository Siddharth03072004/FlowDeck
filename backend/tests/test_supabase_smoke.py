import os

import pytest
from sqlalchemy import create_engine, text

from app.database import database_url_from_environment

pytestmark = [
    pytest.mark.supabase,
    pytest.mark.skipif(
        os.environ.get("RUN_SUPABASE_SMOKE") != "1",
        reason="Set RUN_SUPABASE_SMOKE=1 to opt in to a read-only PostgreSQL connection check",
    ),
]


def test_supabase_database_connection_uses_ssl() -> None:
    if not os.environ.get("DATABASE_URL"):
        pytest.fail("DATABASE_URL is required when RUN_SUPABASE_SMOKE=1")
    engine = create_engine(database_url_from_environment())
    try:
        assert engine.dialect.name == "postgresql"
        assert engine.url.host and (
            engine.url.host.endswith("supabase.co")
            or engine.url.host.endswith("supabase.com")
        ), "DATABASE_URL must point to Supabase for this connectivity check"
        assert engine.url.query.get("sslmode") != "disable"
        with engine.connect() as connection:
            assert connection.execute(text("SELECT 1")).scalar_one() == 1
            assert connection.connection.driver_connection.pgconn.ssl_in_use is True
    finally:
        engine.dispose()
