"""Browser Remote Debugging Port Selector Capability (FR-002).

Allocates available TCP ports for Chromium DevTools Protocol (CDP) debugging.
"""

from __future__ import annotations

import socket

from modules.shared.src.browser.contract_browser_protocol import (
    IBrowserSelectorProtocol,
)
from modules.shared.src.common.taxonomy_common_error import BraveBrowserError
from modules.shared.src.common.taxonomy_common_vo import PortNumber
from modules.shared.src.common.utility_common_logger import logger


# ─── Block 1: Module Declaration ─────────────────────────────
class BrowserPortSelector(IBrowserSelectorProtocol):
    """Capability implementing dynamic remote debugging port allocation."""

    def __init__(self, default_start: int = 9222) -> None:
        self._default_start = default_start

    # ─── Block 2: Module Contract ─────────────────────────────
    def select_free_port(self, base_port: PortNumber | None = None) -> PortNumber:
        """Scan and allocate an available TCP port for remote debugging."""
        start = (
            base_port
            if base_port is not None and base_port > 0
            else self._default_start
        )
        allocated = find_free_port(start)
        logger.info("Allocated remote debugging port", port=allocated)
        return allocated

    # ─── Block 3: Module Helpers ─────────────────────────────
    def __repr__(self) -> str:
        return f"BrowserPortSelector(default_start={self._default_start})"


def find_free_port(start_port: PortNumber | int = 9222) -> PortNumber:
    """Scan ports starting from base port until an available TCP port is bound."""
    for port in range(int(start_port), int(start_port) + 100):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", port))
                return PortNumber(port)
            except OSError:
                continue
    raise BraveBrowserError(
        f"Could not find an available TCP port in range {start_port}-{int(start_port) + 100}."
    )
