"""Browser Kind Selection Capability (FR-007).

Validates the requested browser kind against the known Chromium-based set
and returns the canonical BrowserKind VO before binary resolution.
"""

from __future__ import annotations

from typing import cast

from modules.shared.src.browser.contract_browser_protocol import (
    IBrowserKindSelectorProtocol,
)
from modules.shared.src.common.taxonomy_common_error import BraveBrowserError
from modules.shared.src.common.taxonomy_common_vo import BrowserKind


# ─── Block 1: Module Declaration ─────────────────────────────
class BrowserKindSelector(IBrowserKindSelectorProtocol):
    """Capability selecting and validating the browser kind."""

    _KNOWN_KINDS: frozenset[str] = frozenset({"brave", "chrome", "chromium", "edge"})

    def __init__(self) -> None:
        pass

    # ─── Block 2: Module Contract ─────────────────────────────
    def select_browser_kind(self, browser_type: BrowserKind | str) -> BrowserKind:
        """Validate the requested browser kind against the known Chromium-based set."""
        kind = str(browser_type).strip().lower()
        if kind not in self._KNOWN_KINDS:
            raise BraveBrowserError(
                f"Unknown browser kind {kind!r}; "
                f"expected one of {sorted(self._KNOWN_KINDS)}"
            )
        return cast(BrowserKind, kind)

    # ─── Block 3: Module Helpers ─────────────────────────────
    def __repr__(self) -> str:
        return "BrowserKindSelector()"
