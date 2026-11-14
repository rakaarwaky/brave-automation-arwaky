"""Profile mutation mechanics shared across profile capabilities.

Stateless standalone functions only: Local State backup/lock/write, profile
creation (ensure_profiles), and directory renaming (rename_profile_dir).
Credential, discovery, and guard helpers are resolved at call time via
importlib so this module's top-level imports stay taxonomy-only (AES201:
utility → taxonomy).
"""

from __future__ import annotations

import contextlib
import importlib
import json
import logging
import os
import secrets
import shutil
import time
from pathlib import Path
from typing import Any, Final

from modules.shared.src.common.taxonomy_common_error import (
    BraveBrowserError,
    ConfigurationError,
)
from modules.shared.src.common.taxonomy_common_vo import ProfileOutcome

_logger = logging.getLogger("baa.profile.mutation")

_CHROME_EPOCH_SHIFT_SECONDS: Final[float] = 11_644_473_600.0  # 1601-01-01 -> unix epoch


def _creation_time_us() -> int:
    """Chrome-epoch (1601-01-01) microseconds, as stored in profile.creation_time."""
    return int((time.time() + _CHROME_EPOCH_SHIFT_SECONDS) * 1_000_000)


def _case_insensitive_match(name: str, existing: set[str]) -> str | None:
    lowered = name.lower()
    for candidate in sorted(existing):
        if candidate.lower() == lowered:
            return candidate
    return None


def _backup_local_state(path: Path) -> Path | None:
    """Create a unique, private backup of Local State before mutation."""
    if not path.exists():
        return None

    stamp = time.strftime("%Y%m%d-%H%M%S")
    for _ in range(10):
        suffix = secrets.token_hex(3)
        candidate = path.with_name(f"{path.name}.baa-backup-{stamp}-{suffix}")
        if not candidate.exists():
            break
    else:
        candidate = path.with_name(f"{path.name}.baa-backup-{stamp}-{time.time_ns()}")

    shutil.copy2(path, candidate)
    with contextlib.suppress(OSError):
        os.chmod(candidate, 0o600)

    _logger.warning("Backed up Brave Local State: %s", str(candidate))
    return candidate


def _write_local_state(path: Path, state: dict[str, Any]) -> None:
    _fs = importlib.import_module("modules.shared.src.common.utility_common_fs")
    _fs.write_private_text(path, json.dumps(state, separators=(",", ":")))


@contextlib.contextmanager
def _profile_registry_lock(user_data_dir: Path):
    """Acquire an advisory non-blocking lock to avoid concurrent baa profile mutations."""
    import fcntl

    if fcntl is None:
        yield
        return

    user_data_dir.mkdir(parents=True, mode=0o700, exist_ok=True)
    lock_path = user_data_dir / ".baa-profile.lock"
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (BlockingIOError, OSError) as exc:
            raise BraveBrowserError(
                "Another profile provisioning process is currently modifying this Brave user-data directory."
            ) from exc
        yield
    finally:
        with contextlib.suppress(OSError):
            fcntl.flock(fd, fcntl.LOCK_UN)
        with contextlib.suppress(OSError):
            os.close(fd)


def _create_profiles_batch(user_data_dir: Path, names: list[str]) -> None:
    """Register multiple profiles with Brave and seed their Preferences in one batch."""
    _fs = importlib.import_module("modules.shared.src.common.utility_common_fs")
    _discovery = importlib.import_module(
        "modules.shared.src.common.utility_profile_discovery"
    )
    ensure_private_dir = _fs.ensure_private_dir
    write_private_text = _fs.write_private_text
    local_state_path = _discovery.local_state_path
    read_local_state = _discovery.read_local_state

    if not names:
        return

    state = read_local_state(user_data_dir)
    profile_block = state.setdefault("profile", {})
    if not isinstance(profile_block, dict):
        profile_block = {}
        state["profile"] = profile_block

    info_cache = profile_block.setdefault("info_cache", {})
    if not isinstance(info_cache, dict):
        info_cache = {}
        profile_block["info_cache"] = info_cache

    metrics = profile_block.setdefault("metrics", {})
    if not isinstance(metrics, dict):
        metrics = {}
        profile_block["metrics"] = metrics

    bucket = metrics.get("next_bucket_index", 1)
    if not isinstance(bucket, int) or bucket < 1:
        used_buckets = [
            attrs["metrics_bucket_index"]
            for attrs in info_cache.values()
            if isinstance(attrs, dict)
            and isinstance(attrs.get("metrics_bucket_index"), int)
        ]
        bucket = max(used_buckets, default=0) + 1

    order = profile_block.get("profiles_order")
    if not isinstance(order, list):
        order = list(info_cache.keys())
        profile_block["profiles_order"] = order

    ls_path = local_state_path(user_data_dir)
    backup_path = _backup_local_state(ls_path)

    created_dirs: list[Path] = []
    try:
        now = time.time()
        created_count = 0

        for name in names:
            dir_path = user_data_dir / name
            if dir_path.is_symlink():
                raise BraveBrowserError(
                    f"Refusing to provision symlinked profile directory: {dir_path}"
                )
            if not dir_path.exists():
                created_dirs.append(dir_path)
            ensure_private_dir(dir_path)

            preferences = dir_path / "Preferences"
            if preferences.is_symlink():
                raise BraveBrowserError(
                    f"Refusing to write Preferences through symlink: {preferences}"
                )
            if not preferences.exists():
                prefs = {
                    "profile": {
                        "name": name,
                        "avatar_index": 26,
                        "creation_time": _creation_time_us(),
                        "exit_type": "Normal",
                        "managed": False,
                        "using_default_name": False,
                    }
                }
                write_private_text(
                    preferences, json.dumps(prefs, separators=(",", ":"))
                )

            info_cache[name] = {
                "name": name,
                "active_time": now,
                "metrics_bucket_index": bucket,
                "background_apps": False,
                "force_signin_profile_locked": False,
                "gaia_id": "",
                "managed_user_id": "",
                "user_name": "",
                "is_using_default_avatar": True,
                "is_using_default_name": False,
            }
            bucket += 1

            if name not in order:
                order.append(name)
            created_count += 1

        metrics["next_bucket_index"] = bucket
        created = profile_block.get("profiles_created")
        if isinstance(created, int):
            profile_block["profiles_created"] = created + created_count

        _write_local_state(ls_path, state)
    except Exception:
        for d in created_dirs:
            with contextlib.suppress(OSError):
                shutil.rmtree(d)
        if backup_path and backup_path.exists():
            with contextlib.suppress(OSError):
                shutil.copy2(backup_path, ls_path)
        raise


def _create_profile(user_data_dir: Path, name: str) -> None:
    """Register name with Brave and seed its Preferences (single-profile wrapper)."""
    _create_profiles_batch(user_data_dir, [name])


def ensure_profiles(
    names: list[str] | None = None,
    user_data_dir: Path | None = None,
    dry_run: bool = False,
    assume_not_running: bool = False,
    csv_path: Path | str | None = None,
    is_running: Any = None,
) -> list[ProfileOutcome]:
    """Make each profile from profile.csv exist as a Brave profile."""
    _credential = importlib.import_module(
        "modules.shared.src.common.utility_profile_credential"
    )
    _discovery = importlib.import_module(
        "modules.shared.src.common.utility_profile_discovery"
    )
    _guard = importlib.import_module("modules.shared.src.common.utility_profile_guard")

    if is_running is None:
        is_running = _guard.brave_is_running

    user_data_dir = Path(user_data_dir) if user_data_dir else None

    if names is None:
        target_csv = csv_path or "profile.csv"
        csv_file = Path(target_csv).expanduser()
        if not csv_file.is_file():
            raise ConfigurationError(
                f"Profile CSV file not found: {csv_file}. Run 'baa init' to create a template or specify profile names."
            )
        names = list(_credential.load_profile_credentials_from_csv(csv_file).keys())
    if not names:
        return []

    names = _credential.sort_profile_names(names)

    base = user_data_dir or _discovery.brave_user_data_dir()

    if dry_run:
        running = is_running(base)
        if running is True:
            _logger.warning(
                "Brave appears to be running; dry-run will not write changes: %s",
                str(base),
            )
        elif running is None:
            _logger.warning(
                "Cannot verify whether Brave is running; dry-run will not write changes: %s",
                str(base),
            )
    else:
        running = is_running(base)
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

    info_cache = _discovery.discover_profiles(base)
    existing: set[str] = set(info_cache.keys())

    if base.is_dir():
        try:
            for entry in base.iterdir():
                if (
                    entry.is_symlink()
                    or not entry.is_dir()
                    or entry.name.startswith(".")
                ):
                    continue
                if (entry / "Preferences").is_file():
                    existing.add(entry.name)
        except OSError as exc:
            _logger.warning(
                "Could not inspect user data directory entries: %s", str(exc)
            )

    d_index = _discovery.display_name_index(info_cache)

    outcomes: list[ProfileOutcome] = []
    to_create: list[str] = []
    pending_lower: set[str] = set()

    for raw in names:
        name = _credential.validate_profile_name(raw)
        lowered = name.lower()

        match = _case_insensitive_match(name, existing)
        if match is None:
            match = d_index.get(lowered)

        if match is not None:
            outcomes.append({"name": name, "dir_name": match, "status": "exists"})
            note = "" if match == name else f" (dir: {match})"
            _logger.info(f"  OK     : {name}{note} already registered")
            continue

        if lowered in pending_lower:
            outcomes.append({"name": name, "dir_name": name, "status": "exists"})
            _logger.info(f"  OK     : {name} already requested in this batch")
            continue

        if dry_run:
            outcomes.append(
                {"name": name, "dir_name": name, "status": "would-create"}
            )
            _logger.info(f"  DRY-RUN: {name} (would create)")
            continue

        to_create.append(name)
        pending_lower.add(lowered)
        existing.add(name)
        d_index[lowered] = name

    if to_create:
        with _profile_registry_lock(base):
            _create_profiles_batch(base, to_create)
            for name in to_create:
                outcomes.append({"name": name, "dir_name": name, "status": "created"})
                _logger.info(f"  CREATED: {name}")

    return outcomes


def rename_profile_dir(
    old_name: str,
    new_name: str,
    user_data_dir: Path | str | None = None,
    assume_not_running: bool = False,
) -> dict[str, Any]:
    """Rename a profile directory and update Local State info_cache and profiles_order."""
    _credential = importlib.import_module(
        "modules.shared.src.common.utility_profile_credential"
    )
    _discovery = importlib.import_module(
        "modules.shared.src.common.utility_profile_discovery"
    )
    _guard = importlib.import_module("modules.shared.src.common.utility_profile_guard")

    base = (
        Path(user_data_dir)
        if user_data_dir
        else _discovery.brave_user_data_dir()
    )

    safe_new_name = _credential.validate_profile_name(new_name)
    if safe_new_name.lower() == "default":
        raise BraveBrowserError("Profile name 'Default' is reserved.")

    running = _guard.brave_is_running(base)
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

    info_cache = _discovery.discover_profiles(base)
    lowered_new = safe_new_name.lower()
    old_dir = _discovery.resolve_profile_dir(old_name, base)
    for dir_name, attrs in info_cache.items():
        if dir_name == old_dir:
            continue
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
    if (base / safe_new_name).is_dir() and old_dir != safe_new_name:
        raise BraveBrowserError(
            f"Profile name {safe_new_name!r} already exists as a directory "
            f"under {base}. Choose a different name."
        )

    if old_dir not in info_cache and not (base / old_dir).is_dir():
        raise BraveBrowserError(
            f"Profile {old_name!r} not found under {base}. "
            "No matching directory name or display name in Local State."
        )

    with _profile_registry_lock(base):
        ls_path = _discovery.local_state_path(base)
        state = _discovery.read_local_state(base)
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
            for idx, order_entry in enumerate(profiles_order):
                if order_entry == old_dir:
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
                with contextlib.suppress(OSError):
                    shutil.copy2(backup_path, ls_path)
            raise BraveBrowserError(
                f"Failed to rename profile directory {old_dir!r} to "
                f"{safe_new_name!r}: {exc}"
            ) from exc

        _update_profile_preferences(new_path / "Preferences", safe_new_name)

    _logger.info(
        "Profile renamed old=%s new=%s user_data_dir=%s",
        old_dir,
        safe_new_name,
        str(base),
    )

    return {
        "status": "renamed",
        "old": old_dir,
        "new": safe_new_name,
        "user_data_dir": str(base),
    }


# ─── Prune helpers ────────────────────────────────────────
# These live in utility_profile_mutation (not the taxonomy-only
# utility_profile_prune) so that the reconcile capability can
# import them alongside the other mutation helpers without a
# cross-utility dependency.

_PRUNE_DATA_DIR_MARKERS: tuple[str, ...] = (
    "Cookies",
    "Cookies-journal",
    "Login Data",
    "History",
    "IndexedDB",
    "Local Storage",
    "Session Storage",
    "Web Data",
)

_PRUNE_CACHE_DIR_MARKERS: tuple[str, ...] = (
    "GPUCache",
    "blob_storage",
    "Code Cache",
    "Cache",
    "Safe Browsing",
)


def is_profile_data_dir(dir_path: Path) -> bool:
    """Return True if dir_path holds user data that must never be silently pruned."""
    if not dir_path.is_dir() or dir_path.is_symlink():
        return False
    if not (dir_path / "Preferences").is_file():
        return False
    for marker in _PRUNE_DATA_DIR_MARKERS:
        if (dir_path / marker).is_file():
            return True
    return False


def safe_prune_unknown(
    base: Path,
    ls_path: Path,
    unknown_names: list[str],
) -> None:
    """Remove unknown profile dirs from Local State and filesystem, safely.

    - Refuses to run while the browser is confirmed to be running, because
      pruning a live user-data dir destroys live session data.
    - Any dir that still holds user data (Cookies, Login Data, History,
      IndexedDB, Local Storage, etc.) is moved to .baa-pruned-backups/
      under base instead of rmtree, and logged as protected.
    - Cache-only dirs are moved to .baa-pruned-backups/ as well, so that
      the user can recover them if the prune was mistaken.
    """
    _guard = importlib.import_module("modules.shared.src.common.utility_profile_guard")
    _fs = importlib.import_module("modules.shared.src.common.utility_common_fs")
    _discovery = importlib.import_module(
        "modules.shared.src.common.utility_profile_discovery"
    )

    running = _guard.brave_is_running(base)
    if running is True:
        raise BraveBrowserError(
            f"Cannot prune profiles: {base} is currently held by a running browser. "
            "Close Brave before pruning, or this will destroy live session data."
        )

    with _profile_registry_lock(base):
        state = _discovery.read_local_state(base)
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

        pruned: list[str] = []
        protected: list[str] = []
        backup_root = base / ".baa-pruned-backups"

        for dir_name in unknown_names:
            if dir_name.lower() == "default":
                continue
            dir_path = base / dir_name
            has_data = dir_path.is_dir() and not dir_path.is_symlink()
            holds_user_data = is_profile_data_dir(dir_path) if has_data else False

            if has_data:
                if holds_user_data:
                    protected.append(dir_name)
                    _logger.warning(
                        "Prune: protecting profile dir with user data (moved to backup): %s (%s)",
                        dir_name,
                        str(dir_path),
                    )
                # Move dir to backup area rather than rmtree, in both cases.
                _fs.ensure_private_dir(backup_root)
                backup_dest = backup_root / dir_name
                try:
                    shutil.move(str(dir_path), str(backup_dest))
                except OSError as exc:
                    protected.append(dir_name)
                    _logger.warning(
                        "Prune: could not back up profile dir; leaving in place: %s (%s): %s",
                        dir_name,
                        str(dir_path),
                        exc,
                    )
                    continue

            # Remove the registry entry regardless of whether the dir existed on disk.
            reg_info.pop(dir_name, None)
            if dir_name in order:
                order.remove(dir_name)
            pruned.append(dir_name)

        profile_block["profiles_order"] = order
        _write_local_state(ls_path, state)

        _logger.info(
            "Prune complete: pruned=%s protected=%s",
            pruned,
            protected,
        )


def _update_profile_preferences(prefs_path: Path, new_name: str) -> None:
    """Update the profile name in Preferences, skipping silently if absent or malformed."""
    _fs = importlib.import_module("modules.shared.src.common.utility_common_fs")
    write_private_text = _fs.write_private_text

    if not prefs_path.is_file():
        return
    try:
        with open(prefs_path, "r", encoding="utf-8") as f:
            prefs: dict[str, Any] = json.load(f)
    except (json.JSONDecodeError, OSError):
        return
    pref_profile = prefs.get("profile")
    if not isinstance(pref_profile, dict):
        pref_profile = {}
        prefs["profile"] = pref_profile
    pref_profile["name"] = new_name
    write_private_text(
        prefs_path, json.dumps(prefs, separators=(",", ":"))
    )
