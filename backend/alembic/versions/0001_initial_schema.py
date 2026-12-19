"""Initial PostgreSQL and SQLite compatible telemetry schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-14 10:18:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _pk_column() -> sa.Column:
    pk_type = sa.BigInteger().with_variant(sa.Integer(), "sqlite")
    return sa.Column("id", pk_type, primary_key=True, autoincrement=True)


def _timestamp_column(name: str = "timestamp") -> sa.Column:
    ts_type = sa.DateTime(timezone=True).with_variant(sa.String(length=32), "sqlite")
    return sa.Column(name, ts_type, nullable=False)


def upgrade() -> None:
    op.create_table(
        "scan_logs",
        _pk_column(),
        _timestamp_column("timestamp"),
        sa.Column("scan_type", sa.String(length=16), nullable=False),
        sa.Column("scam_category", sa.String(length=120), nullable=False),
        sa.Column("risk_level", sa.String(length=16), nullable=False),
        sa.CheckConstraint(
            "scan_type IN ('text', 'url', 'image', 'audio', 'call', 'apk')",
            name="ck_scan_logs_scan_type",
        ),
        sa.CheckConstraint(
            "risk_level IN ('SAFE', 'CAUTION', 'HIGH_RISK')",
            name="ck_scan_logs_risk_level",
        ),
    )
    op.create_index("idx_scan_logs_ts", "scan_logs", ["timestamp"], unique=False)

    op.create_table(
        "sos_alerts",
        _pk_column(),
        _timestamp_column("timestamp"),
        sa.Column("scam_type", sa.String(length=80), nullable=False),
        sa.Column("delivery_status", sa.String(length=16), nullable=False),
        sa.Column("language", sa.String(length=16), nullable=False),
        sa.CheckConstraint(
            "delivery_status IN ('sent', 'fallback')",
            name="ck_sos_alerts_delivery_status",
        ),
    )
    op.create_index("idx_sos_alerts_ts", "sos_alerts", ["timestamp"], unique=False)

    op.create_table(
        "reported_numbers",
        sa.Column("phone_key", sa.String(length=64), primary_key=True),
        sa.Column("display_number", sa.String(length=40), nullable=False),
        sa.Column(
            "report_count",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column(
            "last_scam_type",
            sa.String(length=100),
            nullable=False,
            server_default=sa.text("'Spam / Fraud Call'"),
        ),
        sa.Column(
            "country_code",
            sa.String(length=12),
            nullable=False,
            server_default=sa.text("''"),
        ),
        sa.Column(
            "region",
            sa.String(length=80),
            nullable=False,
            server_default=sa.text("''"),
        ),
        _timestamp_column("last_reported_at"),
    )


def downgrade() -> None:
    op.drop_table("reported_numbers")
    op.drop_index("idx_sos_alerts_ts", table_name="sos_alerts")
    op.drop_table("sos_alerts")
    op.drop_index("idx_scan_logs_ts", table_name="scan_logs")
    op.drop_table("scan_logs")
