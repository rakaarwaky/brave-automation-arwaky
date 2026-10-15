"""Brave Profile Provisioning & Local State Management Capability."""

from __future__ import annotations

import contextlib
import json
import os
import secrets
import shutil
import time
from pathlib import Path
from typing import Any, Final

try:
    import fcntl as _fcntl

    fcntl: Any = _fcntl
except ImportError:
    fcntl = None

from modules.shared.src.profile.contract_profile_protocol import (
    IProfileImporterProtocol,
)
from modules.shared.src.taxonomy_common_error import (
    BraveBrowserError,
    ConfigurationError,
)
from modules.shared.src.taxonomy_common_vo import ProfileName, ProfileOutcome
from modules.shared.src.utility_common_fs import (
    ensure_private_dir,
    write_private_text,
)
from modules.shared.src.utility_common_logger import logger
from modules.shared.src.utility_profile_credential import (
    load_profile_credentials_from_csv,
    sort_profile_names,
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

_CHROME_EPOCH_SHIFT_SECONDS: Final[float] = 11_644_473_600.0  # 1601-01-01 -> unix epoch


# ─── Block 1: Class Definition & Constructor ──────────────
class ProfileImporter(IProfileImporterProtocol):
    """Capability implementing browser profile import and Local State provisioning."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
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

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def __repr__(self) -> str:
        return "ProfileImporter()"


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

    logger.warning("Backed up Brave Local State", backup=str(candidate))
    return candidate


def _write_local_state(path: Path, state: dict[str, Any]) -> None:
    write_private_text(path, json.dumps(state, separators=(",", ":")))


@contextlib.contextmanager
def _profile_registry_lock(user_data_dir: Path):
    """Acquire an advisory non-blocking lock to avoid concurrent baa profile mutations."""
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
) -> list[ProfileOutcome]:
    """Make each profile from profile.csv exist as a Brave profile."""
    if names is None:
        target_csv = csv_path or "profile.csv"
        csv_file = Path(target_csv).expanduser()
        if not csv_file.is_file():
            raise ConfigurationError(
                f"Profile CSV file not found: {csv_file}. Run 'baa init' to create a template or specify profile names."
            )
        names = list(load_profile_credentials_from_csv(csv_file).keys())
    if not names:
        return []

    names = sort_profile_names(names)

    base = user_data_dir or brave_user_data_dir()

    if dry_run:
        running = brave_is_running(base)
        if running is True:
            logger.warning(
                "Brave appears to be running; dry-run will not write changes.",
                user_data_dir=str(base),
            )
        elif running is None:
            logger.warning(
                "Cannot verify whether Brave is running; dry-run will not write changes.",
                user_data_dir=str(base),
            )
    else:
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
            logger.warning(
                "Could not inspect user data directory entries", error=str(exc)
            )

    d_index = display_name_index(info_cache)

    outcomes: list[ProfileOutcome] = []
    to_create: list[str] = []
    pending_lower: set[str] = set()

    for raw in names:
        name = validate_profile_name(raw)
        lowered = name.lower()

        match = _case_insensitive_match(name, existing)
        if match is None:
            match = d_index.get(lowered)

        if match is not None:
            outcomes.append({"name": name, "dir_name": match, "status": "exists"})
            note = "" if match == name else f" (dir: {match})"
            logger.info(f"  OK     : {name}{note} already registered")
            continue

        if lowered in pending_lower:
            outcomes.append({"name": name, "dir_name": name, "status": "exists"})
            logger.info(f"  OK     : {name} already requested in this batch")
            continue

        if dry_run:
            outcomes.append({"name": name, "dir_name": name, "status": "would-create"})
            logger.info(f"  DRY-RUN: {name} (would create)")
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
                logger.info(f"  CREATED: {name}")

    return outcomes
