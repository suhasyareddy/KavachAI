"""Add shared rate_limit_buckets table for multi-worker API rate limiting

Revision ID: 0002_rate_limits
Revises: 0001_initial_schema
Create Date: 2026-12-14 11:02:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_rate_limits"
down_revision: Union[str, Sequence[str], None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    ts_type = sa.DateTime(timezone=True).with_variant(sa.String(length=32), "sqlite")
    op.create_table(
        "rate_limit_buckets",
        sa.Column("bucket_key", sa.String(length=96), primary_key=True),
        sa.Column("window_start", ts_type, nullable=False),
        sa.Column(
            "request_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("1"),
        ),
    )
    op.create_index(
        "idx_rate_limit_window_start",
        "rate_limit_buckets",
        ["window_start"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("idx_rate_limit_window_start", table_name="rate_limit_buckets")
    op.drop_table("rate_limit_buckets")
