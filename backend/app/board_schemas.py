from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


def to_camel(value: str) -> str:
    first, *rest = value.split("_")
    return first + "".join(word.capitalize() for word in rest)


class ApiModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        str_strip_whitespace=True,
        extra="forbid",
    )


Title = Annotated[str, Field(min_length=1, max_length=200)]
Details = Annotated[str, Field(max_length=10000)]
ColumnTitle = Annotated[str, Field(min_length=1, max_length=120)]


class ColumnData(ApiModel):
    id: str
    title: str
    card_ids: list[str]


class CardData(ApiModel):
    id: str
    title: str
    details: str


class BoardData(ApiModel):
    columns: list[ColumnData]
    cards: dict[str, CardData]


class CreateCardRequest(ApiModel):
    column_id: str
    title: Title
    details: Details = ""


class UpdateCardRequest(ApiModel):
    title: Title | None = None
    details: Details | None = None


class MoveCardRequest(ApiModel):
    column_id: str
    position: Annotated[int, Field(ge=0)]


class RenameColumnRequest(ApiModel):
    title: ColumnTitle


class ChatHistoryMessage(ApiModel):
    role: Literal["user", "assistant"]
    content: Annotated[str, Field(min_length=1, max_length=4000)]


class CreateCardOperation(ApiModel):
    action: Literal["create"]
    column_id: str
    title: Title
    details: Details = ""


class EditCardOperation(ApiModel):
    action: Literal["edit"]
    card_id: str
    title: Title | None = None
    details: Details | None = None


class MoveCardOperation(ApiModel):
    action: Literal["move"]
    card_id: str
    column_id: str
    position: Annotated[int, Field(ge=0)] | None = None


CardOperation = CreateCardOperation | EditCardOperation | MoveCardOperation
