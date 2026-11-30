from typing import Annotated

import json

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, TypeAdapter, ValidationError
from sqlalchemy.orm import Session

from app.auth import require_authenticated_user
from app.board_schemas import (
    BoardData,
    CardOperation,
    ChatHistoryMessage,
    CreateCardOperation,
    EditCardOperation,
    MoveCardOperation,
)
from app.board_service import (
    create_card,
    get_or_create_board,
    move_card,
    serialize_board,
    update_card,
)
from app.database import get_db
from app.openrouter import (
    OpenRouterError,
    OpenRouterNotConfigured,
    OpenRouterTimeout,
    create_chat_completion,
)

router = APIRouter(prefix="/api/ai", tags=["ai"])
ChatMessage = Annotated[str, StringConstraints(min_length=1, max_length=4000, strip_whitespace=True)]


class ChatRequest(BaseModel):
    message: ChatMessage
    history: list[ChatHistoryMessage] = []


class ChatResponse(BaseModel):
    reply: str
    operations: list[CardOperation] = []
    board: BoardData


class StructuredReply(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reply: Annotated[str, StringConstraints(min_length=1, max_length=4000, strip_whitespace=True)]
    operations: list[CardOperation] = Field(default_factory=list, max_length=50)


STRUCTURED_REPLY_ADAPTER = TypeAdapter(StructuredReply)


def _build_messages(
    board: BoardData,
    history: list[ChatHistoryMessage],
    message: str,
) -> list[dict[str, str]]:
    system = (
        "You are the project management board assistant. "
        "Return exactly one JSON object matching this schema: "
        '{"reply":"text","operations":[...]} '
        "where operations contain only create, edit, and move actions. "
        "Create: {action:\"create\",columnId:\"col-id\",title:\"text\",details:\"text\"}. "
        "Edit: {action:\"edit\",cardId:\"card-id\",title?:\"text\",details?:\"text\"}; include at least one of title or details. "
        "Move: {action:\"move\",cardId:\"card-id\",columnId:\"col-id\",position?:number}; omitted position appends to the column. "
        "Do not create, delete, or reorder columns. Do not rename columns. "
        "Do not invent card or column IDs. Use existing board IDs for edit and move. "
        "A move or edit must reference an existing card. No markdown or code fences."
    )
    messages = [
        {"role": "system", "content": system},
        {
            "role": "system",
            "content": "Current board JSON:\n" + board.model_dump_json(by_alias=True),
        },
    ]
    messages.extend(
        {"role": item.role, "content": item.content}
        for item in history
    )
    messages.append({"role": "user", "content": message})
    return messages


def _parse_structured_reply(content: str) -> StructuredReply:
    try:
        data = json.loads(content)
    except json.JSONDecodeError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI provider returned invalid structured output",
        ) from error
    try:
        return STRUCTURED_REPLY_ADAPTER.validate_python(data)
    except ValidationError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI provider returned invalid structured output",
        ) from error


def _validate_operations(
    board: BoardData,
    operations: list[CardOperation],
) -> None:
    column_ids = {column.id for column in board.columns}
    card_ids = set(board.cards)

    for operation in operations:
        if isinstance(operation, CreateCardOperation):
            if operation.column_id not in column_ids:
                raise HTTPException(status_code=422, detail="AI requested an invalid card operation")
        elif isinstance(operation, EditCardOperation):
            if operation.card_id not in card_ids:
                raise HTTPException(status_code=422, detail="AI requested an invalid card operation")
            if operation.title is None and operation.details is None:
                raise HTTPException(status_code=422, detail="AI requested an invalid card operation")
        elif isinstance(operation, MoveCardOperation):
            if operation.card_id not in card_ids or operation.column_id not in column_ids:
                raise HTTPException(status_code=422, detail="AI requested an invalid card operation")
            if operation.position is not None:
                target = next(
                    column for column in board.columns
                    if column.id == operation.column_id
                )
                if operation.position > len(target.card_ids):
                    raise HTTPException(status_code=422, detail="AI requested an invalid card operation")


def _apply_operations(
    session: Session,
    board,
    operations: list[CardOperation],
) -> BoardData:
    try:
        for operation in operations:
            if isinstance(operation, CreateCardOperation):
                create_card(
                    session,
                    board,
                    operation.column_id,
                    operation.title,
                    operation.details,
                )
            elif isinstance(operation, EditCardOperation):
                update_card(
                    session,
                    board,
                    operation.card_id,
                    title=operation.title,
                    details=operation.details,
                )
            elif isinstance(operation, MoveCardOperation):
                target_position = operation.position
                if target_position is None:
                    current = serialize_board(session, board)
                    target = next(
                        column for column in current.columns
                        if column.id == operation.column_id
                    )
                    target_position = len(target.card_ids)
                    if operation.card_id in target.card_ids:
                        target_position -= 1
                move_card(
                    session,
                    board,
                    operation.card_id,
                    operation.column_id,
                    target_position,
                )
        session.flush()
        return serialize_board(session, board)
    except HTTPException:
        raise


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    username: str = Depends(require_authenticated_user),
    session: Session = Depends(get_db),
) -> ChatResponse:
    board = get_or_create_board(session, username)
    board_snapshot = serialize_board(session, board)
    messages = _build_messages(board_snapshot, request.history, request.message.strip())

    try:
        provider_reply = await create_chat_completion(messages)
    except OpenRouterNotConfigured as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI provider is not configured",
        ) from error
    except OpenRouterTimeout as error:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="AI provider timed out",
        ) from error
    except OpenRouterError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI provider request failed",
        ) from error

    structured = _parse_structured_reply(provider_reply)
    _validate_operations(board_snapshot, structured.operations)

    try:
        updated_board = _apply_operations(session, board, structured.operations)
        session.commit()
    except HTTPException:
        session.rollback()
        raise
    except Exception:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="AI requested an invalid card operation",
        )

    return ChatResponse(
        reply=structured.reply,
        operations=structured.operations,
        board=updated_board,
    )
