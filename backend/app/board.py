from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.auth import require_authenticated_user
from app.board_schemas import (
    BoardData,
    CreateCardRequest,
    MoveCardRequest,
    RenameColumnRequest,
    UpdateCardRequest,
)
from app.board_service import (
    create_card,
    delete_card,
    get_or_create_board,
    move_card,
    rename_column,
    serialize_board,
    update_card,
)
from app.database import get_db

router = APIRouter(prefix="/api/board", tags=["board"])


@router.get("", response_model=BoardData)
def read_board(
    username: str = Depends(require_authenticated_user),
    session: Session = Depends(get_db),
) -> BoardData:
    board = get_or_create_board(session, username)
    result = serialize_board(session, board)
    session.commit()
    return result


@router.post("/cards", response_model=BoardData, status_code=201)
def add_card(
    payload: CreateCardRequest,
    username: str = Depends(require_authenticated_user),
    session: Session = Depends(get_db),
) -> BoardData:
    board = get_or_create_board(session, username)
    create_card(session, board, payload.column_id, payload.title, payload.details)
    session.flush()
    result = serialize_board(session, board)
    session.commit()
    return result


@router.patch("/cards/{card_id}", response_model=BoardData)
def edit_card(
    card_id: str,
    payload: UpdateCardRequest,
    username: str = Depends(require_authenticated_user),
    session: Session = Depends(get_db),
) -> BoardData:
    board = get_or_create_board(session, username)
    update_card(
        session,
        board,
        card_id,
        title=payload.title,
        details=payload.details,
    )
    result = serialize_board(session, board)
    session.commit()
    return result


@router.post("/cards/{card_id}/move", response_model=BoardData)
def move_board_card(
    card_id: str,
    payload: MoveCardRequest,
    username: str = Depends(require_authenticated_user),
    session: Session = Depends(get_db),
) -> BoardData:
    board = get_or_create_board(session, username)
    move_card(session, board, card_id, payload.column_id, payload.position)
    result = serialize_board(session, board)
    session.commit()
    return result


@router.delete("/cards/{card_id}", status_code=204)
def remove_card(
    card_id: str,
    username: str = Depends(require_authenticated_user),
    session: Session = Depends(get_db),
) -> Response:
    board = get_or_create_board(session, username)
    delete_card(session, board, card_id)
    session.commit()
    return Response(status_code=204)


@router.patch("/columns/{column_id}", response_model=BoardData)
def rename_board_column(
    column_id: str,
    payload: RenameColumnRequest,
    username: str = Depends(require_authenticated_user),
    session: Session = Depends(get_db),
) -> BoardData:
    board = get_or_create_board(session, username)
    rename_column(session, board, column_id, payload.title)
    result = serialize_board(session, board)
    session.commit()
    return result
