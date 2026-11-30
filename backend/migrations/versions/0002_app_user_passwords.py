"""Add password hashes to application users.

Revision ID: 0002_app_user_passwords
Revises: 0001_initial
Create Date: 2026-11-30
"""

import hashlib
import secrets
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_app_user_passwords"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

PASSWORD_ITERATIONS = 600_000


def _hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("ascii"), PASSWORD_ITERATIONS
    ).hex()
    return f"pbkdf2_sha256${PASSWORD_ITERATIONS}${salt}${digest}"


def upgrade() -> None:
    op.add_column(
        "app_users",
        sa.Column("password_hash", sa.String(length=255), nullable=False, server_default=""),
    )

    bind = op.get_bind()
    legacy_user = bind.execute(
        sa.text("SELECT id FROM app_users WHERE username = 'user'")
    ).first()
    if legacy_user is not None:
        bind.execute(
            sa.text(
                "UPDATE app_users SET password_hash = :password_hash "
                "WHERE username = 'user'"
            ),
            {"password_hash": _hash_password("password")},
        )


def downgrade() -> None:
    op.drop_column("app_users", "password_hash")
