"""Native Brave Password Manager CSV Importer Capability."""

from __future__ import annotations

import csv
import importlib as _importlib
import os
import sqlite3
from pathlib import Path

from modules.password.src.utility_password_crypto import (
    sync_credentials_to_profile_logins,
)
from modules.shared.src.taxonomy_common_constant import (
    PASSWORD_MAX_CSV_SIZE_BYTES,
)
from modules.shared.src.taxonomy_common_error import ConfigurationError
from modules.shared.src.taxonomy_common_vo import ProfileCreds
from modules.shared.src.utility_common_logger import logger

# `modules.9router` begins with a digit, so it cannot be imported with
# literal ``from`` syntax.  Resolve imports via importlib.
_nr_cred_mod = _importlib.import_module(
    "modules.feature_9router.src.utility_profile_credential"
)
sort_credentials_by_site = _nr_cred_mod.sort_credentials_by_site
from modules.shared.src.utility_profile_discovery import (
    brave_user_data_dir,
    get_existing_brave_profiles,
)

from .contract_password_protocol import (
    IPasswordImporterProtocol,
)


# ─── Block 1: Module Declaration ─────────────────────────────
class PasswordImporter(IPasswordImporterProtocol):
    """Capability implementing native password manager CSV import."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Module Contract ─────────────────────────────
    def import_password_csv(
        self,
        csv_path: Path | str,
        sync_profiles: bool = True,
        user_data_dir: Path | str | None = None,
    ) -> dict[str, ProfileCreds]:
        return import_password_csv(
            csv_path=csv_path,
            sync_profiles=sync_profiles,
            user_data_dir=user_data_dir,
        )

    # ─── Block 3: Module Helpers ─────────────────────────────
    def __repr__(self) -> str:
        return "PasswordImporter()"


def import_password_csv(
    csv_path: Path | str,
    sync_profiles: bool = True,
    user_data_dir: Path | str | None = None,
) -> dict[str, ProfileCreds]:
    """Import and parse a Chromium password CSV file and sync to Brave profiles."""
    path = Path(csv_path).resolve()
    if not path.is_file():
        raise ConfigurationError(
            f"Password CSV file not found: {path}. Ensure the file exists and the path is correct."
        )

    file_size = path.stat().st_size
    if file_size > PASSWORD_MAX_CSV_SIZE_BYTES:
        raise ConfigurationError(
            f"Password CSV file exceeds maximum allowed size ({PASSWORD_MAX_CSV_SIZE_BYTES} bytes): {path} ({file_size} bytes)."
        )

    creds: dict[str, ProfileCreds] = {}
    skipped_rows = 0

    try:
        with open(path, "r", newline="", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            try:
                header = next(reader)
            except StopIteration:
                raise ConfigurationError(
                    f"Password CSV file is empty: {path}. Please provide a valid CSV file."
                ) from None

            normalized_header = [h.strip().lower() for h in header]

            url_idx: int | None = None
            user_idx: int | None = None
            pass_idx: int | None = None

            for idx, col in enumerate(normalized_header):
                if col in {"sites", "site", "url", "website", "origin", "hostname"}:
                    url_idx = idx
                elif col in {"username", "user", "login", "account"}:
                    user_idx = idx
                elif col in {"password", "pass"}:
                    pass_idx = idx

            if user_idx is None or pass_idx is None or url_idx is None:
                raise ConfigurationError(
                    f"Invalid CSV header: {header}. Expected format: username,password,sites[,note]"
                )

            seen_usernames: set[str] = set()
            for row_idx, row in enumerate(reader, start=2):
                if not row or len(row) <= max(user_idx, pass_idx):
                    skipped_rows += 1
                    continue

                username = row[user_idx].strip()
                password = row[pass_idx].strip()
                sites = row[url_idx].strip() if len(row) > url_idx else ""

                if not username or not password:
                    logger.warning(
                        "Skipping row with empty username or password in CSV",
                        line=row_idx,
                        username=username,
                        file=str(path),
                    )
                    skipped_rows += 1
                    continue

                if not sites:
                    logger.warning(
                        "URL is empty in CSV row, falling back to default.",
                        line=row_idx,
                        username=username,
                        fallback_url="https://accounts.google.com",
                    )
                    sites = "https://accounts.google.com"

                user_key = username.lower()
                if user_key in seen_usernames:
                    raise ConfigurationError(
                        f"Duplicate entry name '{username}' detected at line {row_idx} in CSV: {path}."
                    )
                seen_usernames.add(user_key)

                prof_name = (
                    username.split("@")[0].strip() if "@" in username else username
                )
                if prof_name in creds:
                    prof_key = username
                else:
                    prof_key = prof_name

                creds[prof_key] = ProfileCreds(
                    username=username,
                    password=password,
                    url=sites,
                )
    except ConfigurationError:
        raise
    except (csv.Error, UnicodeDecodeError, OSError) as exc:
        raise ConfigurationError(
            f"Failed to read or parse password CSV file: {path}. Error: {exc}"
        ) from exc

    creds = sort_credentials_by_site(creds)

    logger.info(
        "Imported passwords from CSV",
        count=len(creds),
        skipped_rows=skipped_rows,
        path=str(path),
    )

    if sync_profiles and creds:
        # Hard isolation guard: tests must never sync to live user browser profiles
        if (
            "PYTEST_CURRENT_TEST" in os.environ
            and not user_data_dir
            and not os.environ.get("BAA_BRAVE_USER_DATA_DIR")
        ):
            logger.debug(
                "Skipping profile password sync during test run without explicit user_data_dir"
            )
            return creds

        try:
            base = Path(user_data_dir) if user_data_dir else brave_user_data_dir()
            if base.is_dir():
                profile_names = get_existing_brave_profiles(base)
                profile_dirs = [base / name for name in profile_names]
                updated = sync_credentials_to_profile_logins(profile_dirs, creds)
                skipped = [name for name in profile_names if name not in updated]
                if updated:
                    logger.info(
                        "Synchronized passwords across Brave profiles",
                        credentials=len(creds),
                        profiles_count=len(updated),
                        profiles=updated,
                    )
                if skipped:
                    logger.warning(
                        "Some profiles were locked by a running Brave instance (close Brave to sync them)",
                        locked_profiles=skipped,
                    )
        except (sqlite3.Error, OSError, RuntimeError, ValueError) as exc:
            logger.warning(
                "Could not synchronize passwords to profiles", error=str(exc)
            )

    return creds
