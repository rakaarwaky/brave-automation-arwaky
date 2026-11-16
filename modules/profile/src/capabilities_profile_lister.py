"""Brave Profile Listing Capability.

Discovers and lists browser profile directories and Local State metadata.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from modules.shared.src.common.taxonomy_common_vo import ProfileName
from modules.shared.src.common.utility_profile_discovery import (
    discover_profiles,
    get_existing_brave_profiles,
)
from modules.shared.src.profile.contract_profile_protocol import IProfileListerProtocol


# ─── Block 1: Module Declaration ─────────────────────────────
class ProfileLister(IProfileListerProtocol):
    """Capability implementing browser profile listing."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Module Contract ─────────────────────────────
    def discover_profiles(
        self,
        user_data_dir: Path | str | None = None,
    ) -> dict[str, dict[str, Any]]:
        return discover_profiles(user_data_dir)

    def get_existing_brave_profiles(
        self,
        user_data_dir: Path | str | None = None,
        browser_type: str = "brave",
    ) -> list[str]:
        return get_existing_brave_profiles(user_data_dir, browser_type)

    # ─── Block 3: Module Helpers ─────────────────────────────
    def __repr__(self) -> str:
        return "ProfileLister()"

    def to_profile_name(self, name: str) -> ProfileName:
        """Wrap profile name string in domain ProfileName value object."""
        return ProfileName(name)
