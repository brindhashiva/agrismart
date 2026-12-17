"""initial tables: users, farms, plots, sensor_devices, sensor_readings

Revision ID: 0001_initial_tables
Revises:
Create Date: 2026-12-17

Phase 2 initial schema per documentation/DATABASE_SCHEMA.md. Only the five Phase 2
entities are created; later migrations add the remaining tables with their features.

Enum-backed columns are VARCHAR with CHECK constraints (native_enum=False) so extending
a vocabulary is a cheap ALTER later.
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_tables"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

USER_ROLE = sa.Enum(
    "farmer", "agronomist", "admin",
    name="user_role", native_enum=False, length=16,
)
DEVICE_TYPE = sa.Enum(
    "simulator", "esp32_node",
    name="sensor_device_type", native_enum=False, length=32,
)
DATA_SOURCE = sa.Enum(
    "simulated", "hardware",
    name="sensor_data_source", native_enum=False, length=32,
)
DEVICE_STATUS = sa.Enum(
    "active", "inactive", "error",
    name="sensor_device_status", native_enum=False, length=32,
)
METRIC = sa.Enum(
    "soil_moisture", "soil_temperature", "air_temperature", "air_humidity",
    "light", "rainfall", "ph", "npk_n", "npk_p", "npk_k", "co2",
    name="sensor_metric", native_enum=False, length=32,
)
QUALITY = sa.Enum(
    "good", "suspect", "interpolated",
    name="sensor_data_quality", native_enum=False, length=32,
)


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=True),
        sa.Column("full_name", sa.String(length=160), nullable=True),
        sa.Column(
            "role", USER_ROLE, nullable=False,
            server_default=sa.text("'farmer'"),
        ),
        sa.Column(
            "preferred_language", sa.String(length=16), nullable=False,
            server_default=sa.text("'en'"),
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("email <> ''", name="ck_users_email_nonempty"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "farms",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("latitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("longitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("area_hectares", sa.Numeric(10, 2), nullable=True),
        sa.Column("soil_type_baseline", sa.String(length=80), nullable=True),
        sa.Column("address_region", sa.String(length=160), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("name <> ''", name="ck_farms_name_nonempty"),
    )
    op.create_index("ix_farms_owner_user_id", "farms", ["owner_user_id"])

    op.create_table(
        "plots",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("farm_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("area_hectares", sa.Numeric(10, 2), nullable=True),
        sa.Column("soil_ph", sa.Numeric(4, 2), nullable=True),
        sa.Column("soil_n", sa.Numeric(8, 3), nullable=True),
        sa.Column("soil_p", sa.Numeric(8, 3), nullable=True),
        sa.Column("soil_k", sa.Numeric(8, 3), nullable=True),
        sa.Column("soil_organic_carbon", sa.Numeric(6, 3), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("name <> ''", name="ck_plots_name_nonempty"),
    )
    op.create_index("ix_plots_farm_id", "plots", ["farm_id"])

    op.create_table(
        "sensor_devices",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("plot_id", sa.Uuid(), nullable=False),
        sa.Column("device_key", sa.String(length=120), nullable=False),
        sa.Column("device_type", DEVICE_TYPE, nullable=False,
                  server_default=sa.text("'simulator'")),
        sa.Column("metric", METRIC, nullable=False),
        sa.Column("unit", sa.String(length=40), nullable=False),
        sa.Column("data_source", DATA_SOURCE, nullable=False,
                  server_default=sa.text("'simulated'")),
        sa.Column("status", DEVICE_STATUS, nullable=False,
                  server_default=sa.text("'active'")),
        sa.Column("calibrated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("calibration_offset", sa.Numeric(12, 6), nullable=False,
                  server_default=sa.text("'0'")),
        sa.Column("calibration_scale", sa.Numeric(12, 6), nullable=False,
                  server_default=sa.text("'1'")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["plot_id"], ["plots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("unit <> ''", name="ck_sensor_devices_unit_nonempty"),
    )
    op.create_index("ix_sensor_devices_device_key", "sensor_devices", ["device_key"],
                    unique=True)
    op.create_index("ix_sensor_devices_plot_id", "sensor_devices", ["plot_id"])
    op.create_index("ix_sensor_devices_data_source", "sensor_devices", ["data_source"])

    op.create_table(
        "sensor_readings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("device_id", sa.Uuid(), nullable=False),
        sa.Column("plot_id", sa.Uuid(), nullable=False),
        sa.Column("farm_id", sa.Uuid(), nullable=False),
        sa.Column("value", sa.Numeric(12, 4), nullable=False),
        sa.Column("raw_value", sa.Numeric(12, 4), nullable=True),
        sa.Column("unit", sa.String(length=40), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("data_source", DATA_SOURCE, nullable=False),
        sa.Column("quality", QUALITY, nullable=False,
                  server_default=sa.text("'good'")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["device_id"], ["sensor_devices.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["plots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        # Idempotent ingestion guard for broker redelivery (see SENSOR_DATA_INTERFACE.md).
        sa.UniqueConstraint(
            "device_id", "recorded_at", name="uq_sensor_readings_device_recorded"
        ),
    )
    op.create_index("ix_sensor_readings_data_source", "sensor_readings", ["data_source"])
    op.create_index(
        "ix_sensor_readings_device_recorded",
        "sensor_readings",
        ["device_id", sa.text("recorded_at DESC")],
    )


def downgrade() -> None:
    op.drop_table("sensor_readings")
    op.drop_table("sensor_devices")
    op.drop_table("plots")
    op.drop_table("farms")
    op.drop_table("users")
