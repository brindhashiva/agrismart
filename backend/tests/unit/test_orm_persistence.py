"""ORM persistence tests against a real SQLAlchemy engine (SQLite file database).

These tests exercise the full model/session layer — inserts, relationships, cascade
deletes, lineage columns and the idempotent ingestion constraint — without requiring a
running PostgreSQL server. PostgreSQL-specific behavior is additionally covered by the
offline migration-SQL test and, when infrastructure is available, tests/integration.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.base import Base
import app.models as models
from app.db import session as db_session


@pytest.fixture()
def sqlite_engine(tmp_path):
    url = f"sqlite:///{tmp_path / 'agrismart_test.db'}"
    engine = create_engine(url, future=True)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()
    # Restore the application engine cache the session module may have picked up.
    db_session.dispose_engine()


def _seed(session: Session) -> models.SensorReading:
    user = models.User(email="farmer@example.org", full_name="Test Farmer")
    farm = models.Farm(owner=user, name="Riverside Farm", area_hectares=12.5)
    plot = models.Plot(farm=farm, name="North plot", area_hectares=3.2)
    device = models.SensorDevice(
        plot=plot,
        device_key="sim-plot1-moist-01",
        device_type=models.SensorDeviceType.SIMULATOR,
        metric=models.Metric.SOIL_MOISTURE,
        unit="percent_vwc",
        data_source=models.SensorDataSource.SIMULATED,
        status=models.SensorDeviceStatus.ACTIVE,
    )
    reading = models.SensorReading(
        device=device,
        plot=plot,
        farm=farm,
        value=27.4,
        raw_value=27.4,
        unit="percent_vwc",
        recorded_at=datetime(2026, 12, 17, 8, 41, 2, tzinfo=UTC),
        data_source=models.SensorDataSource.SIMULATED,
    )
    session.add_all([user, farm, plot, device, reading])
    session.commit()
    return reading


def test_relationships_and_lineage_round_trip(sqlite_engine):
    # Use the module session machinery against the test engine.
    db_session.configure_engine(str(sqlite_engine.url))
    with db_session.session_scope() as session:
        _seed(session)

    with db_session.session_scope() as session:
        farm = session.scalars(select(models.Farm)).one()
        assert farm.owner.email == "farmer@example.org"
        plot = farm.plots[0]
        device = plot.sensor_devices[0]
        reading = device.readings[0]
        assert str(reading.farm_id) == str(farm.id)
        assert str(reading.plot_id) == str(plot.id)
        assert reading.data_source == models.SensorDataSource.SIMULATED
        assert reading.quality == models.SensorDataQuality.GOOD
        assert float(reading.value) == pytest.approx(27.4)
        assert reading.recorded_at.replace(tzinfo=UTC) == datetime(
            2026, 12, 17, 8, 41, 2, tzinfo=UTC
        )


def test_user_farm_cascade_delete(sqlite_engine):
    db_session.configure_engine(str(sqlite_engine.url))
    with db_session.session_scope() as session:
        _seed(session)
    with db_session.session_scope() as session:
        user = session.scalars(select(models.User)).one()
        session.delete(user)
    with db_session.session_scope() as session:
        assert session.scalars(select(models.Farm)).all() == []
        assert session.scalars(select(models.Plot)).all() == []
        assert session.scalars(select(models.SensorDevice)).all() == []
        assert session.scalars(select(models.SensorReading)).all() == []


def test_duplicate_device_reading_is_rejected(sqlite_engine):
    db_session.configure_engine(str(sqlite_engine.url))
    with db_session.session_scope() as session:
        first = _seed(session)
        dup = models.SensorReading(
            device_id=first.device_id,
            plot_id=first.plot_id,
            farm_id=first.farm_id,
            value=28.1,
            unit="percent_vwc",
            recorded_at=first.recorded_at,
            data_source=models.SensorDataSource.SIMULATED,
        )
        session.add(dup)
        with pytest.raises(IntegrityError):
            session.commit()


def test_unique_user_email_constraint(sqlite_engine):
    db_session.configure_engine(str(sqlite_engine.url))
    with db_session.session_scope() as session:
        session.add(models.User(email="dup@example.org"))
    with db_session.session_scope() as session:
        session.add(models.User(email="dup@example.org"))
        with pytest.raises(IntegrityError):
            session.commit()


def test_reading_lineage_survives_new_hardware_device(sqlite_engine):
    """A re-registered hardware device does not rewrite simulated history."""
    db_session.configure_engine(str(sqlite_engine.url))
    with db_session.session_scope() as session:
        _seed(session)
    with db_session.session_scope() as session:
        device = session.scalars(select(models.SensorDevice)).one()
        device.device_key = "esp32-node-07"
        device.device_type = models.SensorDeviceType.ESP32_NODE
        device.data_source = models.SensorDataSource.HARDWARE
        session.commit()
    with db_session.session_scope() as session:
        reading = session.scalars(select(models.SensorReading)).one()
        assert reading.data_source == models.SensorDataSource.SIMULATED
        assert reading.device.device_key == "esp32-node-07"


def test_session_scope_rolls_back_on_error(sqlite_engine):
    db_session.configure_engine(str(sqlite_engine.url))
    with pytest.raises(RuntimeError):
        with db_session.session_scope() as session:
            session.add(models.User(email="rollback@example.org"))
            session.flush()
            raise RuntimeError("boom")
    with db_session.session_scope() as session:
        assert (
            session.scalars(
                select(models.User).where(
                    models.User.email == "rollback@example.org"
                )
            ).all()
            == []
        )
