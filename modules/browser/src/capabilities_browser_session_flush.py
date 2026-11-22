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
from modules.shared.src.common.taxonomy_common_error import BraveAutomationError
from modules.shared.src.common.taxonomy_common_vo import PortNumber, ProfileName
from modules.shared.src.common.utility_common_logger import logger
from modules.shared.src.common.utility_profile_port_registry import (
    clear_port_entry,
    write_port_entry,
)


# ─── Block 1: Module Declaration ─────────────────────────────
class BrowserSessionFlusher(IBrowserSessionFlushProtocol):
    """Capability implementing bounded CDP session cookie flushing."""

    _FLUSH_WAIT_SECONDS: float = 1.5

    def __init__(self, wait_seconds: float | None = None) -> None:
        self._wait_seconds: float = (
            wait_seconds if wait_seconds is not None else self._FLUSH_WAIT_SECONDS
        )

    # ─── Block 2: Module Contract ─────────────────────────────
    def flush_cookies(self, proc: Any) -> None:
        """Hold teardown for the bounded flush window so Chromium flushes cookies."""
        try:
            deadline = time.monotonic() + self._wait_seconds
            while time.monotonic() < deadline:
                if self._process_alive(proc):
                    time.sleep(min(0.1, max(0.0, deadline - time.monotonic())))
                    continue
                break
            if self._process_alive(proc):
                logger.warning("Cookie flush window exhausted; browser process still alive")
        except (BraveAutomationError, OSError) as exc:
            logger.warning("Cookie flush aborted: %s", exc)

    def record_port(
        self, profile: ProfileName | str | None, port: PortNumber | int
    ) -> None:
        """Record profile debugging port in registry when browser launches."""
        if profile is not None:
            write_port_entry(profile, port)

    def unrecord_port(self, profile: ProfileName | str | None) -> None:
        """Clear profile debugging port entry from registry on teardown."""
        if profile is not None:
            clear_port_entry(profile)

    # ─── Block 3: Module Helpers ─────────────────────────────
    def __repr__(self) -> str:
        return f"BrowserSessionFlusher(wait={self._wait_seconds}s)"

    @staticmethod
    def _process_alive(proc: Any) -> bool:
        poll = getattr(proc, "poll", None)
        if poll is None:
            return False
        try:
            return poll() is None
        except (OSError, RuntimeError, AttributeError):
            return False
