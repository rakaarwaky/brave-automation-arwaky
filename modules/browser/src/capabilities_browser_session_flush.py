"""Browser Session Cookie Flush Capability (FR-006).

Holds teardown after CDP disconnect so Chromium flushes injected session
cookies into the profile SQLite storage before the process terminates.
"""

from __future__ import annotations

import time
from typing import Any

from modules.shared.src.browser.contract_browser_protocol import (
    IBrowserSessionFlushProtocol,
)
from modules.shared.src.common.utility_common_logger import logger


# ─── Block 1: Class Definition & Constructor ──────────────
class BrowserSessionFlusher(IBrowserSessionFlushProtocol):
    """Capability implementing bounded CDP session cookie flushing."""

    _FLUSH_WAIT_SECONDS: float = 1.5

    def __init__(self, wait_seconds: float | None = None) -> None:
        self._wait_seconds: float = (
            wait_seconds if wait_seconds is not None else self._FLUSH_WAIT_SECONDS
        )

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
    def flush_cookies(self, proc: Any) -> None:
        """Hold teardown for the bounded flush window so Chromium flushes cookies."""
        deadline = time.monotonic() + self._wait_seconds
        while time.monotonic() < deadline:
            if self._process_alive(proc):
                time.sleep(min(0.1, max(0.0, deadline - time.monotonic())))
                continue
            break
        if self._process_alive(proc):
            logger.warning("Cookie flush window exhausted; browser process still alive")

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def __repr__(self) -> str:
        return f"BrowserSessionFlusher(wait={self._wait_seconds}s)"

    @staticmethod
    def _process_alive(proc: Any) -> bool:
        poll = getattr(proc, "poll", None)
        if poll is None:
            return False
        try:
            return poll() is None
        except Exception:  # noqa: BLE001
            return False


# ─── Block 3: Implementation Helpers ──────────────────────
