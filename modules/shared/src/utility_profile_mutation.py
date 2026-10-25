"""Profile mutation mechanics shared across profile capabilities.

Stateless standalone functions only: Local State backup/lock/write, profile
creation (ensure_profiles), and directory renaming (rename_profile_dir).
"""

from __future__ import annotations

import contextlib
import csv
import json
import logging
import os
import re
import secrets
import shutil
import tempfile
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

from modules.shared.src.taxonomy_common_constant import (
    BRAVE_DEFAULT_USER_DATA_DIR_CANDIDATES,
    BRAVE_USER_DATA_DIR_ENV,
    CHROME_USER_DATA_DIR_CANDIDATES,
    CHROMIUM_USER_DATA_DIR_CANDIDATES,
    EDGE_USER_DATA_DIR_CANDIDATES,
    SUPPORTED_BROWSERS,
)
from modules.shared.src.taxonomy_common_error import (
    BraveBrowserError,
    ConfigurationError,
)
from modules.shared.src.taxonomy_common_vo import ProfileName, ProfileOutcome

_logger = logging.getLogger("baa.profile.mutation")

_CONTROL_CHARS_RE: Final[re.Pattern[str]] = re.compile(r"[\x00-\x1f\x7f]")
_MAX_PROFILE_NAME_BYTES: Final[int] = 255
_UNSAFE_PROFILE_CHARS: Final[frozenset[str]] = frozenset('<>:"|*?')
_RESERVED_PROFILE_DIR_NAMES: Final[frozenset[str]] = frozenset(
    {
        "local state",
        "first run",
        "singletoncookie",
        "singletonlock",
        "singletonsocket",
        "lockfile",
        "crashpad",
        ".baa-profile.lock",
        ".baa.lock",
    }
)

_DIR_MODE = 0o700
_FILE_MODE = 0o600

_CHROME_EPOCH_SHIFT_SECONDS: Final[float] = 11_644_473_600.0  # 1601-01-01 -> unix epoch


def validate_profile_name(name: str) -> str:
    """Return name if it is safe to use as a Chromium profile directory."""
    if not isinstance(name, str):
        raise ConfigurationError("Profile name must be a string.")

    stripped = name.strip()
    if not stripped:
        raise ConfigurationError("Profile name is empty after trimming.")

    if stripped.startswith("-"):
        raise ConfigurationError(
            f"Profile name {name!r} starts with '-' (would be parsed as a CLI flag)."
        )

    if "/" in stripped or "\\" in stripped or stripped in {".", ".."}:
        raise ConfigurationError(
            f"Profile name {name!r} is not a safe single directory name."
        )

    if stripped.startswith("."):
        raise ConfigurationError(
            f"Profile name {name!r} starts with '.' (hidden directory)."
        )

    if stripped.endswith("."):
        raise ConfigurationError(f"Profile name {name!r} ends with '.'.")

    if any(ch in stripped for ch in _UNSAFE_PROFILE_CHARS):
        raise ConfigurationError(f"Profile name {name!r} contains unsafe characters.")

    if _CONTROL_CHARS_RE.search(stripped):
        raise ConfigurationError(f"Profile name {name!r} contains control characters.")

    if len(stripped.encode("utf-8")) > _MAX_PROFILE_NAME_BYTES:
        raise ConfigurationError(
            f"Profile name {name!r} exceeds {_MAX_PROFILE_NAME_BYTES} bytes."
        )

    if stripped.lower() in _RESERVED_PROFILE_DIR_NAMES:
        raise ConfigurationError(
            f"Profile name {name!r} is reserved by Brave/Chromium or BAA."
        )

    return stripped


def sort_profile_names(names: Sequence[str]) -> list[str]:
    """Sort profile names alphabetically (case-insensitive, A-Z)."""
    return sorted(names, key=lambda s: str(s).lower())


def load_profile_credentials_from_csv(
    csv_path: Path | str = "profile.csv",
) -> dict[str, Any]:
    """Parse profile credentials from profile.csv or passwords.csv."""
    path = Path(csv_path).expanduser()
    if not path.is_file():
        raise ConfigurationError(f"Profile CSV file not found: {path}")

    profiles: dict[str, Any] = {}
    with open(path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ConfigurationError(f"Empty or headerless CSV file: {path}")

        field_map = {name.strip().lower(): name for name in reader.fieldnames if name}

        if (
            "profile" in field_map
            and "username" in field_map
            and "password" in field_map
        ):
            prof_col = field_map["profile"]
            user_col = field_map["username"]
            pass_col = field_map["password"]
            url_col = field_map.get("url")
            totp_col = (
                field_map.get("totp")
                or field_map.get("2fa")
                or field_map.get("totp_secret")
                or field_map.get("otp")
            )
            for row in reader:
                raw_prof = (row.get(prof_col) or "").strip()
                username = (row.get(user_col) or "").strip()
                password = row.get(pass_col) or ""
                if not raw_prof or not username or not password:
                    continue
                safe_name = validate_profile_name(raw_prof)
                if safe_name in profiles:
                    raise ConfigurationError(
                        f"Duplicate profile name {safe_name!r} found in {path}"
                    )
                entry: Any = {
                    "username": username,
                    "password": password,
                    "url": (row.get(url_col) or "").strip() if url_col else "https://accounts.google.com",
                }
                if totp_col and row.get(totp_col):
                    entry["totp_secret"] = str(row[totp_col]).strip()
                profiles[safe_name] = entry
        elif (
            "username" in field_map
            and "password" in field_map
            and ("url" in field_map or "sites" in field_map or "site" in field_map)
        ):
            user_col = field_map["username"]
            pass_col = field_map["password"]
            sites_col = (
                field_map.get("url") or field_map.get("sites") or field_map.get("site")
            )
            for row in reader:
                username = (row.get(user_col) or "").strip()
                password = row.get(pass_col) or ""
                sites = (
                    (row.get(sites_col) or "").strip() if sites_col else "https://accounts.google.com"
                )
                if not sites:
                    sites = "https://accounts.google.com"
                if not username or not password:
                    continue
                prof_key = (
                    username.split("@")[0].strip() if "@" in username else username
                )
                try:
                    safe_name = validate_profile_name(prof_key)
                except ConfigurationError:
                    safe_name = prof_key
                entry_key = safe_name
                if entry_key in profiles:
                    if (
                        profiles[entry_key].get("username") == username
                        and profiles[entry_key].get("url") == sites
                    ):
                        continue
                    entry_key = f"{username} ({sites})"
                    if entry_key in profiles:
                        continue
                profiles[entry_key] = {
                    "username": username,
                    "password": password,
                    "url": sites,
                }
        else:
            raise ConfigurationError(
                f"CSV must contain 'profile,username,password' or 'url,username,password': {path}"
            )

        if "profile" in field_map:
            return dict(sorted(profiles.items(), key=lambda item: item[0].lower()))
        return dict(
            sorted(
                profiles.items(),
                key=lambda item: (
                    str(item[1].get("url") or item[1].get("sites") or "").lower(),
                    str(item[1].get("username") or "").lower(),
                    str(item[0]).lower(),
                ),
            )
        )


def ensure_private_dir(path: Path) -> Path:
    """Create ``path`` with mode 0700 and return it."""
    newly_created: list[Path] = []
    probe = path
    while probe.parent != probe and not probe.exists():
        newly_created.append(probe)
        probe = probe.parent

    try:
        path.mkdir(parents=True, exist_ok=True, mode=_DIR_MODE)
    except OSError as exc:
        _logger.warning("Could not create private dir %s: %s", path, exc)
        return path

    for target in (path, *newly_created):
        try:
            os.chmod(target, _DIR_MODE)
        except OSError as exc:
            _logger.warning(
                "Could not tighten permissions for %s to 0700: %s", target, exc
            )
    return path


def write_private_text(path: Path, content: str) -> Path:
    """Atomically write ``content`` to ``path`` with mode 0600."""
    ensure_private_dir(path.parent)
    fd, tmp_path_str = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    tmp_path = Path(tmp_path_str)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        with contextlib.suppress(OSError):
            os.chmod(tmp_path, _FILE_MODE)
        os.replace(tmp_path, path)
    except BaseException:
        with contextlib.suppress(OSError):
            tmp_path.unlink(missing_ok=True)
        raise

    try:
        os.chmod(path, _FILE_MODE)
    except OSError:
        pass
    return path


def candidate_user_data_dirs() -> list[Path]:
    """Return plausible Brave user-data dirs on Linux, most standard first."""
    return [Path(p).expanduser() for p in BRAVE_DEFAULT_USER_DATA_DIR_CANDIDATES]


def brave_user_data_dir() -> Path:
    """Resolve the Brave user-data directory."""
    override = os.environ.get(BRAVE_USER_DATA_DIR_ENV, "").strip()
    if override:
        path = Path(override).expanduser()
        if not path.is_absolute():
            raise ConfigurationError(
                f"{BRAVE_USER_DATA_DIR_ENV}={override!r} must be an absolute path."
            )
        if path.exists() and not path.is_dir():
            raise ConfigurationError(
                f"{BRAVE_USER_DATA_DIR_ENV}={override!r} exists but is not a directory."
            )
        return path
    if "PYTEST_CURRENT_TEST" in os.environ:
        import tempfile as _tempfile

        test_dir = Path(_tempfile.gettempdir()) / "baa_test_isolated_brave"
        test_dir.mkdir(parents=True, exist_ok=True)
        return test_dir
    candidates = candidate_user_data_dirs()
    if not candidates:
        raise ConfigurationError(
            "Could not determine a Brave user-data directory on Linux."
        )
    for base in candidates:
        if (base / "Local State").exists():
            return base
    _logger.warning(
        "Brave 'Local State' not found in any known location; using first candidate: %s",
        str(candidates[0]),
    )
    return candidates[0]


def candidate_user_data_dirs_for_browser(browser: str = "brave") -> list[Path]:
    """Return plausible user-data dirs on Linux for the specified browser."""
    b = browser.strip().lower()

    if b == "brave":
        return candidate_user_data_dirs()

    if b in ("chrome", "google-chrome"):
        return [Path(p).expanduser() for p in CHROME_USER_DATA_DIR_CANDIDATES]

    if b == "chromium":
        return [Path(p).expanduser() for p in CHROMIUM_USER_DATA_DIR_CANDIDATES]

    if b in ("edge", "microsoft-edge"):
        return [Path(p).expanduser() for p in EDGE_USER_DATA_DIR_CANDIDATES]

    raise ConfigurationError(
        f"Unsupported browser {browser!r}. Supported browsers: {', '.join(SUPPORTED_BROWSERS)}"
    )


def browser_user_data_dir(browser: str = "brave") -> Path:
    """Resolve the user-data directory for the specified browser."""
    if browser.strip().lower() == "brave":
        return brave_user_data_dir()

    candidates = candidate_user_data_dirs_for_browser(browser)
    for base in candidates:
        if (base / "Local State").exists():
            return base
    _logger.warning(
        "%s 'Local State' not found in known locations; using first candidate: %s",
        browser,
        str(candidates[0]),
    )
    return candidates[0]


def local_state_path(user_data_dir: Path | str | None = None) -> Path:
    """Return the absolute path to the Local State file."""
    base = Path(user_data_dir) if user_data_dir else brave_user_data_dir()
    return base / "Local State"


def read_local_state(user_data_dir: Path | str | None = None) -> dict[str, Any]:
    """Read and parse Local State JSON, returning an empty dict if missing or malformed."""
    path = local_state_path(user_data_dir)
    if not path.is_file():
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError) as e:
        _logger.warning(
            "Failed to read Brave Local State file %s: %s", str(path), str(e)
        )
        return {}


def discover_profiles(
    user_data_dir: Path | str | None = None,
) -> dict[str, dict[str, Any]]:
    """Return the profile.info_cache mapping (dir name -> attributes)."""
    base = Path(user_data_dir) if user_data_dir else brave_user_data_dir()
    data = read_local_state(base)
    profile = data.get("profile")
    if not isinstance(profile, dict):
        return {}
    info = profile.get("info_cache")
    if not isinstance(info, dict):
        return {}
    return {
        str(dir_name): attrs
        for dir_name, attrs in info.items()
        if isinstance(attrs, dict)
    }


def display_name_index(info_cache: dict[str, dict[str, Any]]) -> dict[str, str]:
    """Map lower-cased profile DISPLAY names to their directory names."""
    index: dict[str, str] = {}
    for dir_name, attrs in info_cache.items():
        if not isinstance(attrs, dict):
            continue
        display = attrs.get("name")
        if isinstance(display, str) and display.strip():
            index.setdefault(display.strip().lower(), dir_name)
    return index


def resolve_profile_dir(
    profile_name: str | ProfileName, user_data_dir: Path | str | None = None
) -> str:
    """Map a profile name to its actual Chromium profile directory name."""
    name_str = str(profile_name)
    base = Path(user_data_dir) if user_data_dir else brave_user_data_dir()
    info_cache = discover_profiles(base)

    if name_str in info_cache:
        return name_str

    lowered = name_str.lower()
    for dir_name in info_cache:
        if dir_name.lower() == lowered:
            return dir_name

    d_index = display_name_index(info_cache)
    if lowered in d_index:
        return d_index[lowered]

    return name_str


# --- process guard (inlined from utility_profile_guard) ---

import errno
import socket


def socket_live(path: Path) -> bool | None:
    """Probe an AF_UNIX listener."""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(1.0)
            s.connect(str(path))
        return True
    except FileNotFoundError:
        return False
    except ConnectionRefusedError:
        return False
    except (
        TimeoutError,
        BlockingIOError,
        InterruptedError,
        PermissionError,
        OSError,
    ) as exc:
        if getattr(exc, "errno", None) == errno.ENOENT:
            return False
        if getattr(exc, "errno", None) == errno.ECONNREFUSED:
            return False
        return None


def pid_alive(pid_text: str) -> bool | None:
    """Check if process ID is alive and valid."""
    try:
        pid = int(pid_text)
    except ValueError:
        return None
    if pid <= 3:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return None
    return True


def _default_brave_user_data_dir() -> Path:
    override = os.environ.get(BRAVE_USER_DATA_DIR_ENV, "").strip()
    if override:
        return Path(override).expanduser()
    for candidate in BRAVE_DEFAULT_USER_DATA_DIR_CANDIDATES:
        p = Path(candidate).expanduser()
        if (p / "Local State").exists():
            return p
    return Path(BRAVE_DEFAULT_USER_DATA_DIR_CANDIDATES[0]).expanduser()


def brave_is_running(user_data_dir: Path | str | None = None) -> bool | None:
    """Return True if any browser process is currently holding user_data_dir."""
    if user_data_dir is None:
        target_dir = _default_brave_user_data_dir()
    else:
        target_dir = Path(user_data_dir)

    if not target_dir.is_dir():
        return False

    sock_state = socket_live(target_dir / "SingletonSocket")
    lock = target_dir / "SingletonLock"

    try:
        target = os.readlink(lock)
    except FileNotFoundError:
        if sock_state is True:
            return True
        if sock_state is False:
            return False
        return None
    except OSError:
        return None

    host, _, pid_text = target.rpartition("-")
    host_ok = host in {socket.gethostname(), socket.getfqdn()}
    pid_state = pid_alive(pid_text) if host_ok else None

    if sock_state is True:
        return True

    if pid_state is True:
        return True

    if sock_state is False:
        if pid_state is False:
            return False
        return None

    if pid_state is not None:
        return pid_state

    return None


# --- mutation mechanics ---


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
    write_private_text(path, json.dumps(state, separators=(",", ":")))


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
    is_running=brave_is_running,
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
            _logger.warning(
                "Could not inspect user data directory entries: %s", str(exc)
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
            _logger.info(f"  OK     : {name}{note} already registered")
            continue

        if lowered in pending_lower:
            outcomes.append({"name": name, "dir_name": name, "status": "exists"})
            _logger.info(f"  OK     : {name} already requested in this batch")
            continue

        if dry_run:
            outcomes.append({"name": name, "dir_name": name, "status": "would-create"})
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
    base = (
        Path(user_data_dir)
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

    # Fast-fail before the advisory lock: reject a duplicate new name without
    # holding it. Under the lock we only re-check the on-disk dir because the
    # registry state is immutable while we hold it.
    resolved = resolve_profile_dir(old_name, base)
    if resolved not in info_cache and not (base / resolved).is_dir():
        raise BraveBrowserError(
            f"Profile {old_name!r} not found under {base}. "
            "No matching directory name or display name in Local State."
        )
    old_dir = resolved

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


def _update_profile_preferences(prefs_path: Path, new_name: str) -> None:
    """Update the profile name in Preferences, skipping silently if absent or malformed."""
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
