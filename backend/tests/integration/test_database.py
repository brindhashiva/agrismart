"""Database and migration integration tests.

Run against the docker-compose PostgreSQL database:

    AGRISMART_DB_TESTS=1 pytest tests/integration

They are skipped by default so plain ``pytest`` works without infrastructure.
"""

from __future__ import annotations

import pytest
from sqlalchemy import inspect, text

from tests.conftest import DB_TESTS_ENABLED

pytestmark = pytest.mark.skipif(
    not DB_TESTS_ENABLED, reason="set AGRISMART_DB_TESTS=1 with the compose database"
)


def test_database_connectivity() -> None:
    from app.db.session import get_engine, dispose_engine

    try:
        with get_engine().connect() as connection:
            value = connection.execute(text("SELECT 1")).scalar_one()
        assert value == 1
    finally:
        dispose_engine()


def test_phase2_tables_exist_after_migrations() -> None:
    from app.db.session import dispose_engine

    try:
        from app.db.session import get_engine

        inspector = inspect(get_engine())
        tables = set(inspector.get_table_names())
        expected = {"users", "farms", "plots", "sensor_devices", "sensor_readings"}
        missing = expected - tables
        assert not missing, f"missing tables after migrations: {sorted(missing)}"
    finally:
        dispose_engine()


def test_sensor_readings_lineage_and_uniqueness_constraints() -> None:
    """The migration must enforce idempotent ingestion and lineage columns."""
    from app.db.session import dispose_engine, get_engine

    try:
        engine = get_engine()
        inspector = inspect(engine)
        columns = {column["name"] for column in inspector.get_columns("sensor_readings")}
        assert {"data_source", "device_id", "recorded_at", "farm_id", "plot_id"} <= columns

        indexes = {
            index["name"]
            for index in inspector.get_indexes("sensor_readings")
        }
        assert "ix_sensor_readings_data_source" in indexes

        uniques = {
            constraint["name"]
            for constraint in inspector.get_unique_constraints("sensor_readings")
        }
        assert "uq_sensor_readings_device_recorded" in uniques
    finally:
        dispose_engine()
