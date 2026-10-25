"""Browser Profile Renamer Capability.

Renames an existing profile directory and rewrites Local State atomically.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from modules.profile.src.capabilities_profile_importer import (
    _backup_local_state,
    _profile_registry_lock,
    _write_local_state,
)
from modules.shared.src.profile.contract_profile_protocol import (
    IProfileRenamerProtocol,
)
from modules.shared.src.taxonomy_common_error import BraveBrowserError
from modules.shared.src.utility_common_fs import write_private_text
from modules.shared.src.utility_common_logger import logger
from modules.shared.src.utility_profile_credential import validate_profile_name
from modules.shared.src.utility_profile_discovery import (
    brave_user_data_dir,
    discover_profiles,
    display_name_index,
    local_state_path,
    read_local_state,
)
from modules.shared.src.utility_profile_guard import brave_is_running


# ─── Block 1: Class Definition & Constructor ──────────────
class ProfileRenamer(IProfileRenamerProtocol):
    """Capability implementing browser profile directory renaming."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
    def rename_profile(
        self,
        old_name: str,
        new_name: str,
        user_data_dir: Path | str | None = None,
        assume_not_running: bool = False,
    ) -> dict[str, Any]:
        """Rename a profile directory and update Local State info_cache and profiles_order."""
        base = (
            Path(user_data_dir).expanduser()
            if user_data_dir
            else brave_user_data_dir()
        )

        safe_new_name = validate_profile_name(new_name)
        if safe_new_name.lower() == "default":
            raise BraveBrowserError("Profile name 'Default' is reserved.")

        running = brave_is_running(base)
        if running and not assume_not_running:
            raise BraveBrowserError(
                f"Brave appears to be running and holds {base}. Close it first "
                "(profile registry edits are lost otherwise) or pass --yes if you "
                "are certain it is closed."
            )
        if running is None and not assume_not_running:
            raise BraveBrowserError(
                f"Cannot verify whether Brave is running for {base}; its profile "
                "registry could be clobbered on exit. Close Brave, or pass --yes "
                "to proceed anyway."
            )

        info_cache = discover_profiles(base)
        lowered_new = safe_new_name.lower()
        for dir_name, attrs in info_cache.items():
            if dir_name.lower() == lowered_new:
                raise BraveBrowserError(
                    f"Profile name {safe_new_name!r} already exists as a profile "
                    f"directory {dir_name!r}. Choose a different name."
                )
            display = str(attrs.get("name", "")).strip().lower()
            if display and display == lowered_new:
                raise BraveBrowserError(
                    f"Profile name {safe_new_name!r} is already the display name "
                    f"of profile directory {dir_name!r}. Choose a different name."
                )
        if (base / safe_new_name).is_dir():
            raise BraveBrowserError(
                f"Profile name {safe_new_name!r} already exists as a directory "
                f"under {base}. Choose a different name."
            )

        old_dir = _resolve_old_dir(old_name, info_cache, base)

        with _profile_registry_lock(base):
            ls_path = local_state_path(base)
            state = read_local_state(base)
            profile_block = state.get("profile")
            if not isinstance(profile_block, dict):
                raise BraveBrowserError(
                    f"Profile registry not found in {ls_path}. Nothing to rename."
                )
            registry_info_cache = profile_block.get("info_cache")
            if not isinstance(registry_info_cache, dict):
                registry_info_cache = {}
                profile_block["info_cache"] = registry_info_cache

            entry: Any = registry_info_cache.get(old_dir)
            if not isinstance(entry, dict):
                raise BraveBrowserError(
                    f"Profile directory {old_dir!r} is not registered in Local State."
                )

            backup_path = _backup_local_state(ls_path)

            # Write Local State before renaming: a stale registry entry pointing
            # at a missing dir is recoverable from the backup, whereas a
            # renamed-orphaned dir with an unchanged registry is not.
            registry_info_cache[safe_new_name] = entry
            registry_info_cache.pop(old_dir, None)
            entry["name"] = safe_new_name

            profiles_order = profile_block.get("profiles_order")
            if isinstance(profiles_order, list):
                for idx, entry in enumerate(profiles_order):
                    if entry == old_dir:
                        profiles_order[idx] = safe_new_name
                        break
                else:
                    if safe_new_name not in profiles_order:
                        profiles_order.append(safe_new_name)
            else:
                profiles_order = list(registry_info_cache.keys())
                profile_block["profiles_order"] = profiles_order

            _write_local_state(ls_path, state)

            old_path = base / old_dir
            new_path = base / safe_new_name
            if new_path.exists():
                # Re-check under the lock; conflict check ran before locking.
                raise BraveBrowserError(
                    f"Profile name {safe_new_name!r} already exists under {base}."
                )
            try:
                os.rename(old_path, new_path)
            except OSError as exc:
                if backup_path and backup_path.exists():
                    logger.warning(
                        "Restore Local State backup after failed rename",
                        backup=str(backup_path),
                    )
                raise BraveBrowserError(
                    f"Failed to rename profile directory {old_dir!r} to "
                    f"{safe_new_name!r}: {exc}"
                ) from exc

            prefs_path = new_path / "Preferences"
            if prefs_path.is_file():
                try:
                    with open(prefs_path, "r", encoding="utf-8") as f:
                        prefs: dict[str, Any] = json.load(f)
                except (json.JSONDecodeError, OSError):
                    prefs = {}
                pref_profile = prefs.get("profile")
                if not isinstance(pref_profile, dict):
                    pref_profile = {}
                    prefs["profile"] = pref_profile
                pref_profile["name"] = safe_new_name
                write_private_text(
                    prefs_path, json.dumps(prefs, separators=(",", ":"))
                )

        logger.info(
            "Profile renamed",
            old=old_dir,
            new=safe_new_name,
            user_data_dir=str(base),
        )

        return {
            "status": "renamed",
            "old": old_dir,
            "new": safe_new_name,
            "user_data_dir": str(base),
        }

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def __repr__(self) -> str:
        return "ProfileRenamer()"


def _resolve_old_dir(
    old_name: str,
    info_cache: dict[str, dict[str, Any]],
    base: Path,
) -> str:
    """Resolve old_name to a directory name; raise if it does not exist."""
    stripped = old_name.strip()
    if stripped in info_cache:
        return stripped
    for dir_name in info_cache:
        if dir_name.lower() == stripped.lower():
            return dir_name
    d_index = display_name_index(info_cache)
    resolved = d_index.get(stripped.lower())
    if resolved is not None:
        return resolved
    if (base / stripped).is_dir():
        return stripped
    raise BraveBrowserError(
        f"Profile {old_name!r} not found under {base}. "
        "No matching directory name or display name in Local State."
    )
