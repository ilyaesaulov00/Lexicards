"""Add revoked_tokens table for JWT blacklist

Revision ID: 0002_add_revoked_tokens
Revises: 0001_initial_schema
Create Date: 2026-11-23 12:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_add_revoked_tokens"
down_revision: Union[str, Sequence[str], None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table("revoked_tokens"):
        op.create_table(
            "revoked_tokens",
            sa.Column("jti", sa.String(length=36), primary_key=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column(
                "revoked_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("NOW()"),
            ),
        )

    existing_indexes = {idx["name"] for idx in inspector.get_indexes("revoked_tokens")}
    if "idx_revoked_tokens_expires_at" not in existing_indexes:
        op.create_index(
            "idx_revoked_tokens_expires_at", "revoked_tokens", ["expires_at"]
        )


def downgrade() -> None:
    op.drop_index("idx_revoked_tokens_expires_at", table_name="revoked_tokens")
    op.drop_table("revoked_tokens")
