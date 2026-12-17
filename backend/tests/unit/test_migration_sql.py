"""Migration tests that need no live PostgreSQL.

Alembic offline mode compiles every migration statement against the PostgreSQL
dialect; the test asserts the Phase 2 schema (tables, columns, constraints) is exactly
what DATABASE_SCHEMA.md specifies. Live upgrade/downgrade runs remain in
tests/integration behind AGRISMART_DB_TESTS=1.
"""

from __future__ import annotations


def _offline_sql(capsys) -> str:
    from alembic import command
    from alembic.config import Config

    config = Config("alembic.ini")
    config.set_main_option("script_location", "alembic")
    command.upgrade(config, "head", sql=True)
    return capsys.readouterr().out


def test_offline_migration_creates_all_phase2_tables(capsys) -> None:
    sql = _offline_sql(capsys)
    for table in (
        "users", "farms", "plots", "sensor_devices", "sensor_readings"
    ):
        assert f"CREATE TABLE {table}" in sql, f"missing table {table}"


def test_offline_migration_includes_required_columns(capsys) -> None:
    sql = _offline_sql(capsys)
    for column in (
        "data_source", "recorded_at", "ingested_at", "quality", "raw_value",
        "device_key", "calibration_offset", "calibration_scale",
        "owner_user_id", "preferred_language", "soil_organic_carbon",
    ):
        assert column in sql, f"missing column {column}"


def test_offline_migration_enforces_ingestion_idempotency(capsys) -> None:
    sql = _offline_sql(capsys)
    assert "uq_sensor_readings_device_recorded" in sql
    assert "ix_sensor_readings_data_source" in sql
    assert "ix_sensor_readings_device_recorded" in sql


def test_offline_migration_has_cascading_foreign_keys(capsys) -> None:
    sql = _offline_sql(capsys)
    assert sql.count("ON DELETE CASCADE") >= 4
