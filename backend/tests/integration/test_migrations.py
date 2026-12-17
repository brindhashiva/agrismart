"""Alembic migration smoke test (guarded, runs against the compose database)."""

from __future__ import annotations

import pytest

from tests.conftest import DB_TESTS_ENABLED

pytestmark = pytest.mark.skipif(
    not DB_TESTS_ENABLED, reason="set AGRISMART_DB_TESTS=1 with the compose database"
)


def test_upgrade_and_downgrade_cycle(tmp_path) -> None:
    from alembic import command
    from alembic.config import Config

    config = Config("alembic.ini")

    # Prove the full cycle works from an empty database.
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
