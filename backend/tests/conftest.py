"""Shared pytest fixtures.

Unit tests never touch PostgreSQL: database-dependent checks are monkeypatched or run
behind the AGRISMART_DB_TESTS=1 guard in tests/integration (executed against the
docker-compose database).
"""

from __future__ import annotations

import os

# Test-safe defaults before application settings are cached.
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production")
os.environ.setdefault("POSTGRES_HOST", os.environ.get("POSTGRES_HOST", "localhost"))
os.environ.setdefault("POSTGRES_USER", os.environ.get("POSTGRES_USER", "agrismart"))
os.environ.setdefault("POSTGRES_DB", os.environ.get("POSTGRES_DB", "agrismart"))
os.environ.setdefault("POSTGRES_PASSWORD", os.environ.get("POSTGRES_PASSWORD", "agrismart"))

DB_TESTS_ENABLED = os.environ.get("AGRISMART_DB_TESTS") == "1"
# Keep the ingestion worker out of unit-test processes (no infrastructure here).
os.environ.setdefault("SENSOR_PROVIDERS", "")
os.environ.setdefault("MQTT_PUBLISH_ENABLED", "false")
