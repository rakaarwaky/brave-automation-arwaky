"""Profile discovery and user-data directory resolution utilities.

Stateless standalone functions only.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any, Final

from modules.shared.src.common.taxonomy_common_constant import (
    BRAVE_DEFAULT_USER_DATA_DIR_CANDIDATES,
    BRAVE_USER_DATA_DIR_ENV,
    CHROME_USER_DATA_DIR_CANDIDATES,
    CHROMIUM_USER_DATA_DIR_CANDIDATES,
    EDGE_USER_DATA_DIR_CANDIDATES,
    SUPPORTED_BROWSERS,
)
from modules.shared.src.common.taxonomy_common_error import ConfigurationError
from modules.shared.src.common.taxonomy_common_vo import ProfileName

_logger = logging.getLogger("baa.profile.discovery")

USER_DATA_DIR_ENV: Final[str] = BRAVE_USER_DATA_DIR_ENV


def candidate_user_data_dirs() -> list[Path]:
    """Return plausible Brave user-data dirs on Linux, most standard first."""
    return [Path(p).expanduser() for p in BRAVE_DEFAULT_USER_DATA_DIR_CANDIDATES]


def brave_user_data_dir() -> Path:
    """Resolve the Brave user-data directory."""
    override = os.environ.get(USER_DATA_DIR_ENV, "").strip()
    if override:
        path = Path(override).expanduser()
        if not path.is_absolute():
            raise ConfigurationError(
                f"{USER_DATA_DIR_ENV}={override!r} must be an absolute path."
            )
        if path.exists() and not path.is_dir():
            raise ConfigurationError(
                f"{USER_DATA_DIR_ENV}={override!r} exists but is not a directory."
            )
        return path
    if "PYTEST_CURRENT_TEST" in os.environ:
        import tempfile

        test_dir = Path(tempfile.gettempdir()) / "baa_test_isolated_brave"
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


def get_existing_brave_profiles(
    user_data_dir: Path | str | None = None,
    browser_type: str = "brave",
) -> list[str]:
    """Return list of existing profile directory names."""
    base = Path(user_data_dir) if user_data_dir else browser_user_data_dir(browser_type)
    discovered = set(discover_profiles(base).keys())
    if (base / "Default").is_dir():
        discovered.add("Default")
    if discovered:
        return sorted(discovered)

    profiles: list[str] = []
    if (base / "Default").is_dir():
        profiles.append("Default")
    for child in base.iterdir() if base.is_dir() else []:
        if (
            child.is_dir()
            and child.name.startswith("Profile ")
            and child.name != "Default"
        ):
            profiles.append(child.name)
    return sorted(profiles) or ["Default"]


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
