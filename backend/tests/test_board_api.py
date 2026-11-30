from sqlalchemy import func, select
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from app.board_service import get_or_create_board
from app.models import AppUser, Board, Card


def test_board_api_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/board")

    assert response.status_code == 401


def test_initial_board_has_five_columns_and_is_idempotent(
    signed_in_client: TestClient, database_session: Session
) -> None:
    first = signed_in_client.get("/api/board")
    second = signed_in_client.get("/api/board")

    assert first.status_code == second.status_code == 200
    board = first.json()
    assert [column["id"] for column in board["columns"]] == [
        "col-backlog",
        "col-discovery",
        "col-progress",
        "col-review",
        "col-done",
    ]
    assert len(board["cards"]) == 8
    assert second.json() == board
    assert database_session.scalar(select(func.count()).select_from(AppUser)) == 1
    assert database_session.scalar(select(func.count()).select_from(Board)) == 1
    assert database_session.scalar(select(func.count()).select_from(Card)) == 8


def test_card_crud_move_and_column_rename_persist(
    signed_in_client: TestClient,
) -> None:
    client = signed_in_client
    added = client.post(
        "/api/board/cards",
        json={"columnId": "col-backlog", "title": "  Add tests  ", "details": "Coverage"},
    )
    assert added.status_code == 201
    board = added.json()
    card_id = next(
        card_id
        for card_id, card in board["cards"].items()
        if card["title"] == "Add tests"
    )

    empty_edit = client.patch(f"/api/board/cards/{card_id}", json={})
    assert empty_edit.status_code == 422

    edited = client.patch(
        f"/api/board/cards/{card_id}",
        json={"title": "Add useful tests", "details": "Cover behavior"},
    )
    assert edited.status_code == 200
    assert edited.json()["cards"][card_id]["title"] == "Add useful tests"

    moved = client.post(
        f"/api/board/cards/{card_id}/move",
        json={"columnId": "col-progress", "position": 0},
    )
    assert moved.status_code == 200
    progress = next(column for column in moved.json()["columns"] if column["id"] == "col-progress")
    assert progress["cardIds"][0] == card_id

    renamed = client.patch(
        "/api/board/columns/col-progress", json={"title": "Building"}
    )
    assert renamed.status_code == 200
    assert next(
        column for column in renamed.json()["columns"] if column["id"] == "col-progress"
    )["title"] == "Building"

    removed = client.delete(f"/api/board/cards/{card_id}")
    assert removed.status_code == 204
    persisted = client.get("/api/board").json()
    assert card_id not in persisted["cards"]
    assert next(
        column for column in persisted["columns"] if column["id"] == "col-progress"
    )["title"] == "Building"


def test_invalid_columns_positions_and_other_users_cards_are_rejected(
    signed_in_client: TestClient, database_session: Session
) -> None:
    client = signed_in_client
    board = client.get("/api/board").json()
    user_card_id = next(iter(board["cards"]))

    invalid_column = client.post(
        "/api/board/cards",
        json={"columnId": "col-new", "title": "Not allowed", "details": ""},
    )
    invalid_position = client.post(
        f"/api/board/cards/{user_card_id}/move",
        json={"columnId": "col-backlog", "position": 99},
    )
    assert invalid_column.status_code == 422
    assert invalid_position.status_code == 422

    other_user_board = get_or_create_board(database_session, "future-user")
    database_session.commit()
    other_card_id = str(
        database_session.scalar(
            select(Card.id).where(Card.board_id == other_user_board.id).limit(1)
        )
    )
    response = client.patch(
        f"/api/board/cards/{other_card_id}", json={"title": "Cross-board edit"}
    )
    assert response.status_code == 404


def test_signup_users_receive_separate_boards(
    client: TestClient, database_session: Session
) -> None:
    first_signup = client.post(
        "/api/auth/signup",
        json={
            "username": "alice",
            "password": "strong-pass",
            "confirm_password": "strong-pass",
        },
    )
    assert first_signup.status_code == 201

    first_board = client.get("/api/board").json()
    first_card_id = next(iter(first_board["cards"]))
    client.patch(
        f"/api/board/cards/{first_card_id}",
        json={"title": "Alice-only change"},
    )

    client.post("/api/auth/logout")
    second_signup = client.post(
        "/api/auth/signup",
        json={
            "username": "bob",
            "password": "strong-pass",
            "confirm_password": "strong-pass",
        },
    )
    assert second_signup.status_code == 201

    second_board = client.get("/api/board").json()
    assert "Alice-only change" not in [
        card["title"] for card in second_board["cards"].values()
    ]
    assert len(second_board["cards"]) == 8
    assert database_session.scalar(
        select(func.count()).select_from(AppUser).where(AppUser.username.in_(["alice", "bob"]))
    ) == 2

