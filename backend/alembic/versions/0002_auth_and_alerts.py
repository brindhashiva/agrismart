"""auth refresh tokens and sensor alerts

Revision ID: 0002_auth_and_alerts
Revises: 0001_initial_tables
Create Date: 2026-12-17

Phase 3 additions:
- refresh_tokens: hashed, revocable refresh-token rotation state for authentication.
- sensor_alerts: threshold/scenario alerts with the reading's data-source lineage.
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_auth_and_alerts"
down_revision: Union[str, None] = "0001_initial_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DATA_SOURCE = sa.Enum(
    "simulated", "hardware",
    name="sensor_data_source", native_enum=False, length=32,
)
ALERT_TYPE = sa.Enum(
    "threshold_low", "threshold_high", "stale", "simulated_scenario",
    name="sensor_alert_type", native_enum=False, length=32,
)
ALERT_SEVERITY = sa.Enum(
    "info", "warning", "critical",
    name="sensor_alert_severity", native_enum=False, length=32,
)


def upgrade() -> None:
    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("token_hash <> ''", name="ck_refresh_tokens_hash_nonempty"),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])
    op.create_index("ix_refresh_tokens_token_hash", "refresh_tokens", ["token_hash"],
                    unique=True)

    op.create_table(
        "sensor_alerts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("device_id", sa.Uuid(), nullable=False),
        sa.Column("plot_id", sa.Uuid(), nullable=False),
        sa.Column("farm_id", sa.Uuid(), nullable=False),
        sa.Column("alert_type", ALERT_TYPE, nullable=False),
        sa.Column("severity", ALERT_SEVERITY, nullable=False,
                  server_default=sa.text("'warning'")),
        sa.Column("message", sa.String(length=500), nullable=False),
        sa.Column("data_source", DATA_SOURCE, nullable=False),
        sa.Column("observed_value", sa.Numeric(12, 4), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["device_id"], ["sensor_devices.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["plots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["resolved_by_user_id"], ["users.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("message <> ''", name="ck_sensor_alerts_message_nonempty"),
    )
    op.create_index("ix_sensor_alerts_device_id", "sensor_alerts", ["device_id"])
    op.create_index("ix_sensor_alerts_farm_id", "sensor_alerts", ["farm_id"])
    op.create_index("ix_sensor_alerts_plot_id", "sensor_alerts", ["plot_id"])


def downgrade() -> None:
    op.drop_table("sensor_alerts")
    op.drop_table("refresh_tokens")
