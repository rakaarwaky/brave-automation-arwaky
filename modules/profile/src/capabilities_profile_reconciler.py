"""Brave Profile Reconciliation Capability.

Detects drift between Local State, on-disk profile directories, and profile.csv,
and optionally prunes unknown profiles or auto-fixes missing/mismatched ones.
"""

from __future__ import annotations

import contextlib
import shutil
from pathlib import Path
from typing import Any

from modules.profile.src.capabilities_profile_importer import (
    _backup_local_state,
    _profile_registry_lock,
    _write_local_state,
    ensure_profiles,
)
from modules.profile.src.capabilities_profile_renamer import ProfileRenamer
from modules.shared.src.profile.contract_profile_protocol import (
    IProfileReconcilerProtocol,
)
from modules.shared.src.taxonomy_common_error import (
    BraveBrowserError,
    ConfigurationError,
)
from modules.shared.src.utility_common_logger import logger
from modules.shared.src.utility_profile_credential import (
    load_profile_credentials_from_csv,
    validate_profile_name,
)
from modules.shared.src.utility_profile_discovery import (
    brave_user_data_dir,
    discover_profiles,
    display_name_index,
    local_state_path,
    read_local_state,
)
from modules.shared.src.utility_profile_guard import brave_is_running


# ─── Block 1: Class Definition & Constructor ──────────────
class ProfileReconciler(IProfileReconcilerProtocol):
    """Capability implementing browser profile drift detection and remediation."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
    def reconcile_profiles(
        self,
        csv_path: Path | str | None = None,
        user_data_dir: Path | str | None = None,
        browser_type: str = "brave",
        dry_run: bool = False,
        prune: bool = False,
        auto_fix: bool = False,
    ) -> dict[str, Any]:
        """Detect drift between Local State, on-disk directories, and profile.csv; optionally prune and auto-fix."""
        base = (
            Path(user_data_dir)
            if user_data_dir
            else brave_user_data_dir()
        )

        # Desired profile names from profile.csv.
        target_csv = csv_path or "profile.csv"
        try:
            credentials = load_profile_credentials_from_csv(target_csv)
        except ConfigurationError:
            if prune or auto_fix:
                raise
            credentials = {}
        desired = {validate_profile_name(name) for name in credentials}

        # Registered profiles (Local State info_cache) and on-disk dirs.
        info_cache = discover_profiles(base)
        on_disk: set[str] = set()
        if base.is_dir():
            for entry in base.iterdir():
                if (
                    entry.is_symlink()
                    or not entry.is_dir()
                    or entry.name.startswith(".")
                ):
                    continue
                if (entry / "Preferences").is_file():
                    on_disk.add(entry.name)

        # Match each CSV name to a registered dir.
        csv_to_dir: dict[str, str | None] = {}
        for name in sorted(desired):
            csv_to_dir[name] = _match_registered_dir(name, info_cache)

        matched_dirs = {d for d in csv_to_dir.values() if d is not None}

        missing: list[dict[str, str]] = []
        mismatched: list[dict[str, str]] = []
        for name in sorted(desired):
            dir_name = csv_to_dir[name]
            if dir_name is None:
                missing.append({"name": name})
            elif dir_name != name:
                mismatched.append(
                    {
                        "dir_name": dir_name,
                        "display_name": str(
                            info_cache.get(dir_name, {}).get("name", dir_name)
                        ),
                        "csv_name": name,
                    }
                )

        unknown_names: list[str] = []
        unknown: list[dict[str, str | None]] = []
        for dir_name in sorted(set(info_cache.keys()) | on_disk):
            if dir_name.lower() == "default":
                continue
            if dir_name not in matched_dirs:
                unknown_names.append(dir_name)
                unknown.append(
                    {
                        "dir_name": dir_name,
                        "display_name": info_cache.get(dir_name, {}).get("name"),
                    }
                )

        total_drift = len(unknown) + len(missing) + len(mismatched)
        report = {
            "status": "clean" if total_drift == 0 else "drift",
            "total_drift": total_drift,
            "unknown": unknown,
            "missing": missing,
            "mismatched": mismatched,
        }

        if not prune and not auto_fix:
            return report

        if dry_run:
            return report

        # Mutation: guard, backup, then remediate. Prune first when both are set.
        running = brave_is_running(base)
        if running is True:
            raise BraveBrowserError(
                f"Brave appears to be running and holds {base}. Close it first "
                "before pruning or auto-fixing profiles."
            )
        if running is None:
            raise BraveBrowserError(
                f"Cannot verify whether Brave is running for {base}; its profile "
                "registry could be clobbered on exit. Close Brave first."
            )

        ls_path = local_state_path(base)
        _backup_local_state(ls_path)

        if prune:
            _prune_unknown(base, ls_path, unknown_names)

        if auto_fix:
            _auto_fix_missing_and_mismatched(base, missing, mismatched)

        return report

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def __repr__(self) -> str:
        return "ProfileReconciler()"


def _match_registered_dir(
    csv_name: str, info_cache: dict[str, dict[str, Any]]
) -> str | None:
    """Return the registered dir matching csv_name: case-insensitive dir name first, then display name."""
    lowered = csv_name.lower()
    for dir_name in info_cache:
        if dir_name.lower() == lowered:
            return dir_name
    return display_name_index(info_cache).get(lowered)


def _prune_unknown(
    base: Path,
    ls_path: Path,
    unknown_names: list[str],
) -> None:
    """Remove unknown profile dirs from Local State registry and filesystem."""
    with _profile_registry_lock(base):
        state = read_local_state(base)
        profile_block = state.get("profile")
        if not isinstance(profile_block, dict):
            profile_block = {}
            state["profile"] = profile_block
        reg_info = profile_block.get("info_cache")
        if not isinstance(reg_info, dict):
            reg_info = {}
            profile_block["info_cache"] = reg_info
        order = profile_block.get("profiles_order")
        if not isinstance(order, list):
            order = []
        for dir_name in unknown_names:
            if dir_name.lower() == "default":
                continue
            reg_info.pop(dir_name, None)
            if dir_name in order:
                order.remove(dir_name)
        profile_block["profiles_order"] = order
        _write_local_state(ls_path, state)

        for dir_name in unknown_names:
            if dir_name.lower() == "default":
                continue
            dir_path = base / dir_name
            if dir_path.is_dir() and not dir_path.is_symlink():
                with contextlib.suppress(OSError):
                    shutil.rmtree(dir_path)
                logger.info(
                    "Pruned profile directory", profile=dir_name, path=str(dir_path)
                )


def _auto_fix_missing_and_mismatched(
    base: Path,
    missing: list[dict[str, str]],
    mismatched: list[dict[str, str]],
) -> None:
    """Create missing profiles then rename mismatched folders, in deterministic order."""
    if missing:
        missing_names = [m["name"] for m in missing]
        ensure_profiles(
            names=missing_names,
            user_data_dir=base,
            dry_run=False,
            csv_path=None,
        )

    renamer = ProfileRenamer()
    for mm in mismatched:
        renamer.rename_profile(
            old_name=mm["dir_name"],
            new_name=mm["csv_name"],
            user_data_dir=base,
        )
