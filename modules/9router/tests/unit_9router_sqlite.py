"""Unit tests for the 9router SQLite utility + constants.

Verifies the ``existing_provider_emails`` helper reads the 9router
``providerConnections`` table from a real temporary SQLite DB, and that the
9router-specific constants carry the documented 9router values. The feature
package is imported through the digit-safe ``modules.feature_9router`` alias
(registered in ``modules/shared/src/__init__.py``).
"""

from __future__ import annotations

import sqlite3
import tempfile
from pathlib import Path

from modules.feature_9router.src.taxonomy_9router_constant import (
    NINE_ROUTER_AGY_PROVIDER,
    NINE_ROUTER_DASHBOARD_URL,
    NINE_ROUTER_DEFAULT_BASE_URL,
    NINE_ROUTER_PROVIDER_TABLE,
)
from modules.feature_9router.src.utility_9router_sqlite import (
    existing_provider_emails,
    resolve_db_path,
)


class TestNineRouterSqlite:
    def test_existing_provider_emails_reads_providerconnections(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = str(Path(tmp) / "data.sqlite")
            conn = sqlite3.connect(db_path)
            conn.execute(
                "CREATE TABLE providerConnections ("
                "id TEXT PRIMARY KEY, provider TEXT NOT NULL, email TEXT)"
            )
            conn.execute(
                "INSERT INTO providerConnections (id, provider, email) VALUES "
                "('1', 'antigravity', 'a@example.com'), "
                "('2', 'kilocode', 'b@example.com'), "
                "('3', 'kilocode', NULL)"
            )
            conn.commit()
            conn.close()

            assert existing_provider_emails("antigravity", db_path) == {"a@example.com"}
            assert existing_provider_emails("kilocode", db_path) == {"b@example.com"}
            assert existing_provider_emails("cline", db_path) == set()

    def test_resolve_db_path_expands_home(self) -> None:
        assert resolve_db_path(None).endswith(".9router/db/data.sqlite")


class TestNineRouterConstants:
    def test_9router_defaults(self) -> None:
        assert NINE_ROUTER_DEFAULT_BASE_URL == "http://localhost:20128"
        assert NINE_ROUTER_DASHBOARD_URL == "http://localhost:20128/dashboard/"
        assert NINE_ROUTER_AGY_PROVIDER == "antigravity"
        assert NINE_ROUTER_PROVIDER_TABLE == "providerConnections"
