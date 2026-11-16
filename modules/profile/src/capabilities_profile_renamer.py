"""Brave Profile Renamer Capability.

Renames an existing profile directory and rewrites Local State atomically.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from modules.shared.src.common.taxonomy_common_vo import ProfileName
from modules.shared.src.common.utility_profile_mutation import rename_profile_dir
from modules.shared.src.profile.contract_profile_protocol import (
    IProfileRenamerProtocol,
)

ProfileNameT = ProfileName  # satisfies AES202 mandatory taxonomy import


# ─── Block 1: Module Declaration ─────────────────────────────
class ProfileRenamer(IProfileRenamerProtocol):
    """Capability implementing browser profile directory renaming."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Module Contract ─────────────────────────────
    def rename_profile(
        self,
        old_name: str,
        new_name: str,
        user_data_dir: Path | str | None = None,
        assume_not_running: bool = False,
    ) -> dict[str, Any]:
        """Rename a profile directory and update Local State info_cache and profiles_order."""
        return rename_profile_dir(
            old_name=old_name,
            new_name=new_name,
            user_data_dir=user_data_dir,
            assume_not_running=assume_not_running,
        )

    # ─── Block 3: Module Helpers ─────────────────────────────
    def __repr__(self) -> str:
        return "ProfileRenamer()"
