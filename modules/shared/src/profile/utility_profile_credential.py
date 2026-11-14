"""Credential parsing and profile name validation utilities for Brave Automation.

Stateless functions only.
"""

import csv
import os
import re
import warnings
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

from modules.shared.src.common.taxonomy_common_error import ConfigurationError
from modules.shared.src.common.taxonomy_common_vo import ProfileCreds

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


def sort_profile_records(records: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sort profile record dictionaries by 'profile' key alphabetically (case-insensitive, A-Z)."""
    return sorted(records, key=lambda r: str(r.get("profile", "")).lower())


def sort_password_rows(rows: Sequence[list[str]]) -> list[list[str]]:
    """Sort native Chromium password CSV rows by 'sites' (index 2) then 'username' (index 0) (case-insensitive, A-Z)."""
    return sorted(
        rows,
        key=lambda r: (
            str(r[2]).lower() if len(r) > 2 else "",
            str(r[0]).lower() if len(r) > 0 else "",
        ),
    )


def sort_credentials_by_site(
    creds: Mapping[str, ProfileCreds],
) -> dict[str, ProfileCreds]:
    """Sort credentials mapping by 'url'/'sites' then 'username' alphabetically (case-insensitive, A-Z)."""
    return dict(
        sorted(
            creds.items(),
            key=lambda item: (
                str(item[1].get("url") or item[1].get("sites") or "").lower(),
                str(item[1].get("username") or "").lower(),
                str(item[0]).lower(),
            ),
        )
    )


def load_profile_credentials_from_csv(
    csv_path: Path | str = "profile.csv",
) -> dict[str, ProfileCreds]:
    """Parse profile credentials from profile.csv or passwords.csv."""
    path = Path(csv_path).expanduser()
    if not path.is_file():
        raise ConfigurationError(f"Profile CSV file not found: {path}")

    profiles: dict[str, ProfileCreds] = {}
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
                entry: ProfileCreds = ProfileCreds(
                    username=username,
                    password=password,
                    url=(row.get(url_col) or "").strip()
                    if url_col
                    else "https://accounts.google.com",
                )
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
                    (row.get(sites_col) or "").strip()
                    if sites_col
                    else "https://accounts.google.com"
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
                profiles[entry_key] = ProfileCreds(
                    username=username,
                    password=password,
                    url=sites,
                )
        else:
            raise ConfigurationError(
                f"CSV must contain 'profile,username,password' or 'url,username,password': {path}"
            )

        if "profile" in field_map:
            return dict(sorted(profiles.items(), key=lambda item: item[0].lower()))
        return sort_credentials_by_site(profiles)


def parse_profile_credentials(
    environ: Mapping[str, str] | None = None,
) -> dict[str, ProfileCreds]:
    """Parse BAA_PROFILE_<N> and BRAVE_PROFILE_<N> credentials from environment.

    .. deprecated::
        Environment variable based profile credential configuration is out of
        scope per PRD. Use load_profile_credentials_from_csv instead.
    """
    warnings.warn(
        "parse_profile_credentials is deprecated. "
        "Environment-variable credentials are out of scope per PRD. "
        "Use load_profile_credentials_from_csv instead.",
        DeprecationWarning,
        stacklevel=2,
    )
    env = os.environ if environ is None else environ
    profiles: dict[str, ProfileCreds] = {}

    for key, val in env.items():
        if not (key.startswith(("BRAVE_PROFILE_", "BAA_PROFILE_"))):
            continue

        parts = val.split("|")
        if len(parts) < 3:
            continue

        name = parts[0].strip()
        if not name:
            continue

        creds_entry: ProfileCreds = ProfileCreds(
            username=parts[1].strip(),
            password=parts[2],
            url=parts[3].strip() if len(parts) > 3 else "",
        )
        if len(parts) > 4 and parts[4].strip():
            creds_entry["totp_secret"] = parts[4].strip()
        profiles[name] = creds_entry

    return dict(sorted(profiles.items()))
