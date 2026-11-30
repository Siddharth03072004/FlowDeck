from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Timestamped:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class AppUser(Timestamped, Base):
    __tablename__ = "app_users"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    username: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(
        String(255), nullable=False, default="", server_default=""
    )


class Board(Timestamped, Base):
    __tablename__ = "boards"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("app_users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False, default="My Board")
    backlog_title: Mapped[str] = mapped_column(
        String(120), nullable=False, default="Backlog", server_default="Backlog"
    )
    discovery_title: Mapped[str] = mapped_column(
        String(120), nullable=False, default="Discovery", server_default="Discovery"
    )
    progress_title: Mapped[str] = mapped_column(
        String(120), nullable=False, default="In Progress", server_default="In Progress"
    )
    review_title: Mapped[str] = mapped_column(
        String(120), nullable=False, default="Review", server_default="Review"
    )
    done_title: Mapped[str] = mapped_column(
        String(120), nullable=False, default="Done", server_default="Done"
    )


class Card(Timestamped, Base):
    __tablename__ = "cards"
    __table_args__ = (
        CheckConstraint(
            "column_key IN ('backlog', 'discovery', 'progress', 'review', 'done')",
            name="ck_cards_column_key",
        ),
        CheckConstraint("position >= 0", name="ck_cards_position_nonnegative"),
        UniqueConstraint("board_id", "column_key", "position", name="uq_cards_column_position"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    board_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("boards.id", ondelete="CASCADE"), nullable=False
    )
    column_key: Mapped[str] = mapped_column(String(20), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
