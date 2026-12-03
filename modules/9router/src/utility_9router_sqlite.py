"""Shared SQLite helpers for 9router provider-connection reads.

Stateless, domain-agnostic, used by every 9router capability → AES utility.

9router stores runtime data in SQLite at ``~/.9router/db/data.sqlite``; the
provider table is ``providerConnections`` with a first-class ``email`` column
and a ``provider`` key column (see omniroute skill ``references/sync.md``).
"""

from __future__ import annotations

import logging
import os
import sqlite3

from .taxonomy_9router_constant import (
    NINE_ROUTER_PROVIDER_TABLE,
    NINE_ROUTER_STORAGE_DB_PATH,
)

logger = logging.getLogger(__name__)


def resolve_db_path(
    storage_db: object | None, default: str = NINE_ROUTER_STORAGE_DB_PATH
) -> str:
    """Return an expanded sqlite path from a VO/str or fall back to the 9router default."""
    raw = ""
    value = getattr(storage_db, "value", storage_db)
    if value is not None:
        raw = str(value)
    return os.path.expanduser(raw or default)


def existing_provider_emails(
    provider: str,
    db_path: object | None = None,
    table: str = NINE_ROUTER_PROVIDER_TABLE,
) -> set[str]:
    """Return emails already connected for ``provider`` in the local 9router DB."""
    resolved = resolve_db_path(db_path, NINE_ROUTER_STORAGE_DB_PATH)
    try:
        conn = sqlite3.connect(resolved)
        cur = conn.execute(
            f"SELECT email FROM {table} WHERE provider = ?",
            (provider,),
        )
        return {row[0] for row in cur.fetchall() if row[0]}
    except sqlite3.Error as exc:
        logger.warning(
            "Cannot read existing %s connections (%s); will retry anyway.",
            provider,
            exc,
        )
        return set()
