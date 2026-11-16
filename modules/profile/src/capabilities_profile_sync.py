"""Brave Profile Sync Automation Capability (FR-005).

Automates Brave Sync Chain creation, joining, and data category configuration
via Chromium DevTools Protocol (CDP) and Playwright.
"""

from __future__ import annotations

import shutil
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final


class _FallbackPlaywrightError(Exception):
    """Fallback error class when playwright is not installed."""


if TYPE_CHECKING:
    from playwright.async_api import Error as PlaywrightError
    from playwright.async_api import Page
else:
    try:
        from playwright.async_api import Error as PlaywrightError
        from playwright.async_api import Page
    except ImportError:
        Page = object
        PlaywrightError = _FallbackPlaywrightError

from modules.profile.src.utility_profile_sync import (
    _get_or_create_sync_code_impl,
    _get_sync_status_impl,
    _join_sync_chain_impl,
)
from modules.shared.src.common.taxonomy_common_vo import ProfileCount
from modules.shared.src.profile.contract_profile_protocol import IProfileSyncProtocol

BRAVE_SYNC_URL: Final[str] = "brave://settings/braveSync"
BRAVE_SYNC_SETUP_URL: Final[str] = "brave://settings/braveSync/setup"


# ─── Block 1: Module Declaration ──────────────────────────
class ProfileSyncAutomation(IProfileSyncProtocol):
    """Capability implementing Brave Sync Chain automation for browser profiles."""

    def __init__(self, default_timeout_ms: int = 15000) -> None:
        self._default_timeout_ms = default_timeout_ms

    # ─── Block 2: Module Contract ────────────────────────────
    async def get_or_create_sync_code(
        self,
        page: Any,
        timeout_ms: int = 15000,
    ) -> str:
        """Retrieve existing 24-word sync code or start a new sync chain and return the code."""
        timeout = timeout_ms or self._default_timeout_ms
        return await _get_or_create_sync_code_impl(page, timeout)

    async def join_sync_chain(
        self,
        page: Any,
        sync_code: str,
        sync_everything: bool = True,
        custom_categories: Mapping[str, bool] | None = None,
        timeout_ms: int = 15000,
        force: bool = False,
    ) -> bool:
        """Join an existing sync chain with the provided 24-word code and configure sync categories.

        Set ``force`` to True when the on-disk ``chain_id`` does not yet match
        the source chain — the in-page ``is_enrolled`` check will be skipped and
        the join will always attempt to fill the code.
        """
        timeout = timeout_ms or self._default_timeout_ms
        return await _join_sync_chain_impl(
            page,
            sync_code=sync_code,
            sync_everything=sync_everything,
            custom_categories=custom_categories,
            timeout_ms=timeout,
            force=force,
        )

    async def get_sync_status(
        self,
        page: Any,
        timeout_ms: int = 10000,
    ) -> dict[str, Any]:
        """Check sync enrollment status and configured sync types on page."""
        timeout = timeout_ms or self._default_timeout_ms
        return await _get_sync_status_impl(page, timeout)

    def count_joined_profiles(self, outcomes: list[dict[str, Any]]) -> ProfileCount:
        """Count how many profile sync outcomes report a joined status."""
        return ProfileCount(sum(1 for o in outcomes if o.get("status") == "joined"))

    def backup_preferences(self, pref_path: Path) -> Path | None:
        """Create a backup of Preferences file before sync modifications."""
        try:
            backup_path = pref_path.parent / f"{pref_path.name}.pre-bak"
            shutil.copy2(str(pref_path), str(backup_path))
            return backup_path
        except OSError:
            return None

    # ─── Block 3: Module Helpers ──────────────────────────
    def __repr__(self) -> str:
        return f"ProfileSyncAutomation(default_timeout_ms={self._default_timeout_ms})"
