from collections import defaultdict
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.board_schemas import BoardData, CardData, ColumnData
from app.models import AppUser, Board, Card

COLUMN_DEFINITIONS = (
    ("backlog", "col-backlog", "Backlog", "backlog_title"),
    ("discovery", "col-discovery", "Discovery", "discovery_title"),
    ("progress", "col-progress", "In Progress", "progress_title"),
    ("review", "col-review", "Review", "review_title"),
    ("done", "col-done", "Done", "done_title"),
)
COLUMN_KEY_BY_ID = {column_id: key for key, column_id, _, _ in COLUMN_DEFINITIONS}

INITIAL_CARDS = (
    ("backlog", "Align roadmap themes", "Draft quarterly themes with impact statements and metrics."),
    ("backlog", "Gather customer signals", "Review support tags, sales notes, and churn feedback."),
    ("discovery", "Prototype analytics view", "Sketch initial dashboard layout and key drill-downs."),
    ("progress", "Refine status language", "Standardize column labels and tone across the board."),
    ("progress", "Design card layout", "Add hierarchy and spacing for scanning dense lists."),
    ("review", "QA micro-interactions", "Verify hover, focus, and loading states."),
    ("done", "Ship marketing page", "Final copy approved and asset pack delivered."),
    ("done", "Close onboarding sprint", "Document release notes and share internally."),
)


def _column_key(column_id: str) -> str:
    key = COLUMN_KEY_BY_ID.get(column_id)
    if key is None:
        raise HTTPException(status_code=422, detail="Invalid column")
    return key


def get_or_create_board(session: Session, username: str) -> Board:
    user = session.scalar(select(AppUser).where(AppUser.username == username))
    if user is None:
        user = AppUser(username=username)
        session.add(user)
        session.flush()

    board = session.scalar(select(Board).where(Board.user_id == user.id))
    if board is not None:
        return board

    board = Board(user_id=user.id)
    session.add(board)
    session.flush()

    positions: defaultdict[str, int] = defaultdict(int)
    for column_key, title, details in INITIAL_CARDS:
        session.add(
            Card(
                board_id=board.id,
                column_key=column_key,
                position=positions[column_key],
                title=title,
                details=details,
            )
        )
        positions[column_key] += 1
    session.flush()
    return board


def serialize_board(session: Session, board: Board) -> BoardData:
    cards = session.scalars(
        select(Card)
        .where(Card.board_id == board.id)
        .order_by(Card.column_key, Card.position)
    ).all()
    card_data = {
        str(card.id): CardData(id=str(card.id), title=card.title, details=card.details)
        for card in cards
    }
    ids_by_column: defaultdict[str, list[str]] = defaultdict(list)
    for card in cards:
        ids_by_column[card.column_key].append(str(card.id))

    columns = [
        ColumnData(
            id=column_id,
            title=getattr(board, title_field),
            card_ids=ids_by_column[key],
        )
        for key, column_id, _, title_field in COLUMN_DEFINITIONS
    ]
    return BoardData(columns=columns, cards=card_data)


def _get_owned_card(session: Session, board: Board, card_id: str) -> Card:
    try:
        parsed_id = UUID(card_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail="Card not found") from error
    card = session.get(Card, parsed_id)
    if card is None or card.board_id != board.id:
        raise HTTPException(status_code=404, detail="Card not found")
    return card


def create_card(
    session: Session, board: Board, column_id: str, title: str, details: str
) -> None:
    key = _column_key(column_id)
    next_position = session.scalar(
        select(func.count()).select_from(Card).where(
            Card.board_id == board.id, Card.column_key == key
        )
    )
    session.add(
        Card(
            board_id=board.id,
            column_key=key,
            position=next_position or 0,
            title=title,
            details=details,
        )
    )


def update_card(
    session: Session,
    board: Board,
    card_id: str,
    *,
    title: str | None,
    details: str | None,
) -> None:
    card = _get_owned_card(session, board, card_id)
    if title is None and details is None:
        raise HTTPException(status_code=422, detail="Provide a title or details")
    if title is not None:
        card.title = title
    if details is not None:
        card.details = details


def _rewrite_order(session: Session, ordered: dict[str, list[Card]]) -> None:
    cards = [card for column_cards in ordered.values() for card in column_cards]
    current_max = max((card.position for card in cards), default=-1)
    offset = current_max + len(cards) + 1
    for index, card in enumerate(cards):
        card.position = offset + index
    session.flush()

    for key, column_cards in ordered.items():
        for position, card in enumerate(column_cards):
            card.column_key = key
            card.position = position


def move_card(
    session: Session,
    board: Board,
    card_id: str,
    column_id: str,
    position: int,
) -> None:
    card = _get_owned_card(session, board, card_id)
    target_key = _column_key(column_id)
    ordered: dict[str, list[Card]] = {key: [] for key, _, _, _ in COLUMN_DEFINITIONS}
    for item in session.scalars(
        select(Card).where(Card.board_id == board.id).order_by(Card.column_key, Card.position)
    ):
        ordered[item.column_key].append(item)

    ordered[card.column_key].remove(card)
    target_cards = ordered[target_key]
    if position > len(target_cards):
        raise HTTPException(status_code=422, detail="Position is outside the target column")
    target_cards.insert(position, card)
    _rewrite_order(session, ordered)


def delete_card(session: Session, board: Board, card_id: str) -> None:
    card = _get_owned_card(session, board, card_id)
    session.delete(card)
    session.flush()
    ordered: dict[str, list[Card]] = {key: [] for key, _, _, _ in COLUMN_DEFINITIONS}
    for item in session.scalars(
        select(Card).where(Card.board_id == board.id).order_by(Card.column_key, Card.position)
    ):
        ordered[item.column_key].append(item)
    _rewrite_order(session, ordered)


def rename_column(session: Session, board: Board, column_id: str, title: str) -> None:
    key = _column_key(column_id)
    title_field = next(field for column_key, _, _, field in COLUMN_DEFINITIONS if column_key == key)
    setattr(board, title_field, title)
