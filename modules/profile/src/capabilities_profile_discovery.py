"""Brave Profile and User-Data Directory Discovery Capability."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from modules.shared.src.contract_profile_protocol import IProfileDiscoveryProtocol
from modules.shared.src.taxonomy_common_vo import ProfileName
from modules.shared.src.utility_profile_discovery import (
    discover_profiles,
    get_existing_brave_profiles,
)


# ─── Block 1: Class Definition & Constructor ──────────────
class ProfileDiscoverer(IProfileDiscoveryProtocol):
    """Capability implementing browser profile discovery."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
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

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def __repr__(self) -> str:
        return "ProfileDiscoverer()"

    def to_profile_name(self, name: str) -> ProfileName:
        """Wrap profile name string in domain ProfileName value object."""
        return ProfileName(name)
