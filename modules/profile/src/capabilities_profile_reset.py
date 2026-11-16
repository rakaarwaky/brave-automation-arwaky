"""Browser Profile Reset & Cleanup Capability.

Safely removes profiles from Brave Local State and filesystem.
"""

from __future__ import annotations

import json
import os
import secrets
import shutil
import time
from pathlib import Path
from typing import Any

from modules.shared.src.common.taxonomy_common_error import BraveBrowserError
from modules.shared.src.common.utility_common_fs import write_private_text
from modules.shared.src.common.utility_common_logger import logger
from modules.shared.src.common.utility_profile_discovery import (
    browser_user_data_dir,
    local_state_path,
    read_local_state,
)
from modules.shared.src.common.utility_profile_guard import brave_is_running
from modules.shared.src.profile.contract_profile_protocol import (
    IProfileResetterProtocol,
)


# ─── Block 1: Module Declaration ─────────────────────────────
class ProfileResetter(IProfileResetterProtocol):
    """Capability implementing browser profile deletion and Local State cleanup."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Module Contract ─────────────────────────────
    def reset_profiles(
        self,
        names: list[str] | None = None,
        user_data_dir: Path | str | None = None,
        browser_type: str = "brave",
        assume_not_running: bool = False,
    ) -> dict[str, Any]:
        """Wipe non-default or specified profiles from browser Local State and filesystem."""
        base = (
            Path(user_data_dir)
            if user_data_dir
            else browser_user_data_dir(browser_type)
        )

        running = brave_is_running(base)
        if running and not assume_not_running:
            raise BraveBrowserError(
                f"{browser_type.title()} appears to be running and holds {base}. Close it first "
                "or pass --yes to proceed anyway."
            )

        state = read_local_state(base)
        profile_block = state.get("profile")
        if not isinstance(profile_block, dict):
            return {"status": "success", "deleted_profiles": [], "total_deleted": 0}

        info_cache = profile_block.get("info_cache")
        if not isinstance(info_cache, dict):
            info_cache = {}

        profiles_order = profile_block.get("profiles_order")
        if not isinstance(profiles_order, list):
            profiles_order = []

        # Determine which profiles to remove
        all_dirs = set(info_cache.keys())
        if base.is_dir():
            for child in base.iterdir():
                if (
                    child.is_dir()
                    and not child.is_symlink()
                    and not child.name.startswith(".")
                    and (child / "Preferences").is_file()
                ):
                    all_dirs.add(child.name)

        if names:
            wanted_lower = {n.strip().lower() for n in names if n.strip()}
            targets: list[str] = []
            for d in all_dirs:
                if d.lower() == "default":
                    continue
                attrs = info_cache.get(d, {})
                disp = str(attrs.get("name", "")).strip().lower()
                if d.lower() in wanted_lower or disp in wanted_lower:
                    targets.append(d)
        else:
            targets = [d for d in all_dirs if d.lower() != "default"]

        if not targets:
            logger.info("No matching profiles found to reset.")
            return {"status": "success", "deleted_profiles": [], "total_deleted": 0}

        # Backup Local State (mandatory before any destructive changes)
        ls_path = local_state_path(base)
        if ls_path.exists():
            stamp = time.strftime("%Y%m%d-%H%M%S")
            suffix = secrets.token_hex(3)
            backup_path = base / f"Local State.baa-backup-reset-{stamp}-{suffix}"
            try:
                shutil.copy2(ls_path, backup_path)
                os.chmod(backup_path, 0o600)
            except OSError as exc:
                raise BraveBrowserError(
                    f"Failed to create backup of Local State before profile reset: {exc}"
                ) from exc
            logger.warning(
                "Backed up Brave Local State before reset", backup=str(backup_path)
            )

        # Mutate Local State FIRST before touching filesystem directories
        for d in targets:
            info_cache.pop(d, None)
            if d in profiles_order:
                profiles_order.remove(d)

        profile_block["profiles_order"] = profiles_order
        write_private_text(ls_path, json.dumps(state, separators=(",", ":")))

        # Remove profile directories from filesystem
        deleted_names: list[str] = []
        for d in targets:
            dir_path = base / d
            # Safety check: do not remove base or Default
            if (
                dir_path.is_dir()
                and not dir_path.is_symlink()
                and dir_path.name.lower() != "default"
            ):
                try:
                    shutil.rmtree(dir_path)
                    deleted_names.append(d)
                    logger.info(
                        "Removed profile directory", profile=d, path=str(dir_path)
                    )
                except OSError as exc:
                    logger.warning(
                        "Could not remove profile directory", profile=d, error=str(exc)
                    )
            else:
                deleted_names.append(d)

        logger.info(
            "Profile reset complete",
            total_deleted=len(deleted_names),
            deleted=deleted_names,
        )

        return {
            "status": "success",
            "deleted_profiles": deleted_names,
            "total_deleted": len(deleted_names),
        }

    # ─── Block 3: Module Helpers ─────────────────────────────
    def __repr__(self) -> str:
        return "ProfileResetter()"
