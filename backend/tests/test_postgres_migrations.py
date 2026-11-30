import os
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, inspect, select, text
from sqlalchemy.orm import sessionmaker

from app.auth import require_authenticated_user
from app.database import database_url_from_environment, get_db
from app.main import app
from app.models import AppUser, Board, Card

pytestmark = pytest.mark.postgres


def test_postgres_migration_board_workflow_and_cross_session_persistence() -> None:
    if os.environ.get("RUN_POSTGRES_INTEGRATION") != "1":
        pytest.skip("Set RUN_POSTGRES_INTEGRATION=1 to run against the configured DATABASE_URL")
    if os.environ.get("CONFIRM_DATABASE_IS_DEVELOPMENT") != "1":
        pytest.fail(
            "Set CONFIRM_DATABASE_IS_DEVELOPMENT=1 only after confirming DATABASE_URL "
            "targets a development database"
        )

    engine = create_engine(database_url_from_environment(), pool_pre_ping=True)
    username = f"pg_it_{uuid4().hex}"
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    original_overrides = app.dependency_overrides.copy()
    cleanup_ready = False
    try:
        with engine.connect() as connection:
            ssl_enabled = connection.connection.driver_connection.pgconn.ssl_in_use
            assert ssl_enabled, "PostgreSQL integration URL must establish an SSL connection"

        inspector = inspect(engine)
        tables = set(inspector.get_table_names(schema="public"))
        assert {"app_users", "boards", "cards", "alembic_version"} <= tables
        with engine.connect() as connection:
            revision = connection.execute(
                text("SELECT version_num FROM public.alembic_version")
            ).scalar_one()
        assert revision == "0002_app_user_passwords"

        # Verify the test identity is new, then use it so application data is not touched.
        with factory() as session:
            assert session.scalar(
                select(func.count()).select_from(AppUser).where(AppUser.username == username)
            ) == 0
        cleanup_ready = True

        def override_get_db():
            with factory() as session:
                yield session

        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[require_authenticated_user] = lambda: username

        with TestClient(app) as client:
            initialized = client.get("/api/board")
            assert initialized.status_code == 200
            initial_board = initialized.json()
            initial_progress_ids = next(
                column["cardIds"]
                for column in initial_board["columns"]
                if column["id"] == "col-progress"
            )
            assert [column["id"] for column in initial_board["columns"]] == [
                "col-backlog",
                "col-discovery",
                "col-progress",
                "col-review",
                "col-done",
            ]
            assert len(initial_board["cards"]) == 8
            assert client.get("/api/board").json() == initial_board

            with factory() as session:
                user = session.scalar(select(AppUser).where(AppUser.username == username))
                assert user is not None
                board = session.scalar(select(Board).where(Board.user_id == user.id))
                assert board is not None
                assert session.scalar(
                    select(func.count()).select_from(Card).where(Card.board_id == board.id)
                ) == 8

            first_create = client.post(
                "/api/board/cards",
                json={
                    "columnId": "col-backlog",
                    "title": "Postgres card A",
                    "details": "created",
                },
            )
            second_create = client.post(
                "/api/board/cards",
                json={
                    "columnId": "col-backlog",
                    "title": "Postgres card B",
                    "details": "ordered",
                },
            )
            assert first_create.status_code == second_create.status_code == 201
            first_id = next(
                card_id
                for card_id, card in second_create.json()["cards"].items()
                if card["title"] == "Postgres card A"
            )
            second_id = next(
                card_id
                for card_id, card in second_create.json()["cards"].items()
                if card["title"] == "Postgres card B"
            )

            edited = client.patch(
                f"/api/board/cards/{first_id}",
                json={"title": "Postgres card A edited", "details": "updated"},
            )
            assert edited.status_code == 200

            moved_first = client.post(
                f"/api/board/cards/{first_id}/move",
                json={"columnId": "col-progress", "position": 1},
            )
            assert moved_first.status_code == 200
            moved_second = client.post(
                f"/api/board/cards/{second_id}/move",
                json={"columnId": "col-progress", "position": 0},
            )
            assert moved_second.status_code == 200
            progress = next(
                column for column in moved_second.json()["columns"]
                if column["id"] == "col-progress"
            )
            assert progress["cardIds"] == [
                second_id,
                initial_progress_ids[0],
                first_id,
                initial_progress_ids[1],
            ]

            renamed = client.patch(
                "/api/board/columns/col-progress", json={"title": "Postgres review"}
            )
            assert renamed.status_code == 200

            # A fresh SQLAlchemy session verifies state committed by separate request sessions.
            with factory() as session:
                persisted_first = session.get(Card, UUID(first_id))
                persisted_second = session.get(Card, UUID(second_id))
                assert persisted_first is not None
                assert persisted_first.title == "Postgres card A edited"
                assert persisted_first.details == "updated"
                assert persisted_first.column_key == "progress"
                assert persisted_first.position == 2
                assert persisted_second is not None
                assert persisted_second.column_key == "progress"
                assert persisted_second.position == 0
                user = session.scalar(select(AppUser).where(AppUser.username == username))
                assert user is not None
                board = session.scalar(select(Board).where(Board.user_id == user.id))
                assert board is not None and board.progress_title == "Postgres review"

            removed = client.delete(f"/api/board/cards/{first_id}")
            assert removed.status_code == 204
            with factory() as session:
                assert session.get(Card, UUID(first_id)) is None
                remaining_second = session.get(Card, UUID(second_id))
                assert remaining_second is not None and remaining_second.position == 0

            refreshed = client.get("/api/board").json()
            assert first_id not in refreshed["cards"]
            assert second_id in refreshed["cards"]
            assert next(
                column for column in refreshed["columns"]
                if column["id"] == "col-progress"
            )["title"] == "Postgres review"
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)
        if cleanup_ready:
            # This exact random username is created by this test; cascading foreign keys
            # remove only its board and cards. No existing application rows are touched.
            with engine.begin() as connection:
                connection.execute(
                    text("DELETE FROM public.app_users WHERE username = :username"),
                    {"username": username},
                )
            with factory() as session:
                assert session.scalar(
                    select(func.count()).select_from(AppUser).where(AppUser.username == username)
                ) == 0
        engine.dispose()
