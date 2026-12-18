"""Add destinataire address and make email optional.

Revision ID: a46f9c2d8e13
Revises: 70bd0056ea83
Create Date: 2026-12-18
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a46f9c2d8e13"
down_revision: Union[str, Sequence[str], None] = "70bd0056ea83"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "destinataires",
        sa.Column(
            "adresse",
            sa.String(length=255),
            nullable=False,
            server_default="A completer",
        ),
    )
    op.alter_column(
        "destinataires",
        "adresse",
        existing_type=sa.String(length=255),
        server_default=None,
    )
    op.alter_column(
        "destinataires",
        "email",
        existing_type=sa.String(length=255),
        nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        "destinataires",
        "email",
        existing_type=sa.String(length=255),
        nullable=False,
    )
    op.drop_column("destinataires", "adresse")
