"""Brave Profile Provisioning & Local State Management Capability."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from modules.shared.src.common.taxonomy_common_vo import ProfileName, ProfileOutcome
from modules.shared.src.common.utility_profile_guard import brave_is_running
from modules.shared.src.common.utility_profile_mutation import (
    ensure_profiles as _ensure_profiles,
)
from modules.shared.src.profile.contract_profile_protocol import (
    IProfileImporterProtocol,
)


# ─── Block 1: Module Declaration ─────────────────────────────
class ProfileImporter(IProfileImporterProtocol):
    """Capability implementing browser profile import and Local State provisioning."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Module Contract ─────────────────────────────
    def import_profiles(
        self,
        names: list[ProfileName | str] | None = None,
        user_data_dir: Path | None = None,
        dry_run: bool = False,
        assume_not_running: bool = False,
        csv_path: Path | str | None = None,
    ) -> list[ProfileOutcome]:
        clean_names = [str(n) for n in names] if names is not None else None
        return ensure_profiles(
            names=clean_names,
            user_data_dir=user_data_dir,
            dry_run=dry_run,
            assume_not_running=assume_not_running,
            csv_path=csv_path,
            is_running=brave_is_running,
        )

    def ensure_profiles(
        self,
        names: list[ProfileName | str] | None = None,
        user_data_dir: Path | None = None,
        dry_run: bool = False,
        assume_not_running: bool = False,
        csv_path: Path | str | None = None,
    ) -> list[ProfileOutcome]:
        """Alias for import_profiles."""
        return self.import_profiles(
            names=names,
            user_data_dir=user_data_dir,
            dry_run=dry_run,
            assume_not_running=assume_not_running,
            csv_path=csv_path,
        )

    # ─── Block 3: Module Helpers ─────────────────────────────
    def __repr__(self) -> str:
        return "ProfileImporter()"


def ensure_profiles(
    names: list[str] | None = None,
    user_data_dir: Path | None = None,
    dry_run: bool = False,
    assume_not_running: bool = False,
    csv_path: Path | str | None = None,
    is_running: Any = None,
) -> list[ProfileOutcome]:
    """Make each profile from profile.csv exist as a Brave profile.

    Delegates to the shared utility, binding `is_running` to this module's
    `brave_is_running` so that tests can patch this module's attribute.
    """
    if is_running is None:
        is_running = brave_is_running
    return _ensure_profiles(
        names=names,
        user_data_dir=user_data_dir,
        dry_run=dry_run,
        assume_not_running=assume_not_running,
        csv_path=csv_path,
        is_running=is_running,
    )
