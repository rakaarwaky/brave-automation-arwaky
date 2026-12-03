"""Native Brave Password Manager CSV Exporter Capability."""

from __future__ import annotations

import contextlib
import csv
import importlib as _importlib
import os
import sqlite3
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from modules.password.src.utility_password_crypto import (
    decrypt_brave_password,
    get_brave_encryption_key,
)
from modules.shared.src.taxonomy_common_constant import (
    PASSWORD_CSV_HEADER,
    PASSWORD_DEFAULT_URL,
)
from modules.shared.src.taxonomy_common_error import ConfigurationError
from modules.shared.src.taxonomy_common_vo import ProfileCreds
from modules.shared.src.utility_common_fs import ensure_private_dir
from modules.shared.src.utility_common_logger import logger

# `modules.9router` begins with a digit, so it cannot be imported with
# literal ``from`` syntax.  Resolve imports via importlib.
_nr_cred_mod = _importlib.import_module(
    "modules.feature_9router.src.utility_profile_credential"
)
load_profile_credentials_from_csv = _nr_cred_mod.load_profile_credentials_from_csv
sort_password_rows = _nr_cred_mod.sort_password_rows
validate_profile_name = _nr_cred_mod.validate_profile_name
from modules.shared.src.utility_profile_discovery import (
    brave_user_data_dir,
    get_existing_brave_profiles,
)

from .contract_password_protocol import (
    IPasswordExporterProtocol,
)


# ─── Block 1: Module Declaration ─────────────────────────────
class PasswordExporter(IPasswordExporterProtocol):
    """Capability implementing native password manager CSV export."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Module Contract ─────────────────────────────
    def export_password_csvs(
        self,
        creds: Mapping[str, ProfileCreds] | None = None,
        output_all_dir: Path | str | None = None,
        csv_path: Path | str | None = None,
        output_file: Path | str | None = None,
    ) -> dict[str, Any]:
        return export_password_csvs(
            creds=creds,
            output_all_dir=output_all_dir,
            csv_path=csv_path,
            output_file=output_file,
        )

    # ─── Block 3: Module Helpers ─────────────────────────────
    def __repr__(self) -> str:
        return "PasswordExporter()"


def _resolve_url(raw_url: str | None, profile_name: str) -> str:
    """Resolve login URL with validation and fallback to Google Accounts."""
    cleaned = (raw_url or "").strip()
    if cleaned.startswith(("http://", "https://")):
        return cleaned
    if cleaned:
        logger.warning(
            "URL missing http/https scheme, falling back to default.",
            profile=profile_name,
            provided_url=cleaned,
            fallback_url=PASSWORD_DEFAULT_URL,
        )
    else:
        logger.warning(
            "URL is empty, falling back to default.",
            profile=profile_name,
            fallback_url=PASSWORD_DEFAULT_URL,
        )
    return PASSWORD_DEFAULT_URL


def _atomic_write_csv(target_path: Path, rows: list[list[str]]) -> None:
    """Write CSV atomically with 0600 mode from inception using mkstemp and replace."""
    parent_dir = target_path.parent
    ensure_private_dir(parent_dir)

    tmp_path: Path | None = None
    fd: int | None = None
    try:
        fd, tmp_name = tempfile.mkstemp(
            prefix=f".{target_path.name}.",
            suffix=".tmp",
            dir=str(parent_dir),
        )
        tmp_path = Path(tmp_name)
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
            fd = None
            writer = csv.writer(f)
            writer.writerows(rows)
            f.flush()
            os.fsync(f.fileno())

        os.chmod(tmp_path, 0o600)
        os.replace(str(tmp_path), str(target_path))
        tmp_path = None
    finally:
        if fd is not None:
            os.close(fd)
        if tmp_path is not None and tmp_path.exists():
            with contextlib.suppress(OSError):
                tmp_path.unlink()


def _extract_browser_logins(
    user_data_dir: Path | None = None,
) -> list[tuple[str, str, str]]:
    """Extract and decrypt all saved passwords across Brave profiles."""
    if user_data_dir is None:
        if "PYTEST_CURRENT_TEST" in os.environ:
            return []
        base = brave_user_data_dir()
    else:
        base = user_data_dir

    if not base.is_dir():
        return []

    try:
        enc_key = get_brave_encryption_key()
    except (RuntimeError, OSError, ValueError, TypeError) as exc:
        logger.warning(
            "Failed to retrieve Brave encryption key, skipping browser login extraction",
            error=str(exc),
        )
        return []

    profiles = get_existing_brave_profiles(base)
    extracted: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str]] = set()

    for p_name in profiles:
        db_path = base / p_name / "Login Data"
        if not db_path.is_file():
            continue
        try:
            with contextlib.closing(
                sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            ) as conn:
                cur = conn.cursor()
                cur.execute(
                    "SELECT origin_url, username_value, password_value FROM logins WHERE username_value != ''"
                )
                for origin_url, username, enc_password in cur.fetchall():
                    pair = (username, origin_url)
                    if pair in seen:
                        continue
                    try:
                        plain_password = decrypt_brave_password(enc_password, enc_key)
                    except (ValueError, TypeError, OSError) as exc:
                        logger.debug("Failed decrypting password", error=str(exc))
                        continue
                    if plain_password:
                        seen.add(pair)
                        extracted.append((username, plain_password, origin_url))
        except (sqlite3.Error, OSError) as exc:
            logger.debug(
                "Failed reading profile for export", profile=p_name, error=str(exc)
            )

    return extracted


def _normalize_site(site: str) -> str:
    """Normalize URL by trimming whitespace and trailing slash for deduplication."""
    cleaned = site.strip()
    if cleaned.endswith("/") and "://" in cleaned and not cleaned.endswith("://"):
        return cleaned[:-1]
    return cleaned


def export_password_csvs(
    creds: Mapping[str, ProfileCreds] | None = None,
    output_all_dir: Path | str | None = None,
    csv_path: Path | str | None = None,
    output_file: Path | str | None = None,
    user_data_dir: Path | str | None = None,
) -> dict[str, Any]:
    """Baca semua password di Brave kemudian merge ke file CSV bernama passwords.csv."""
    if creds is not None and not creds:
        raise ConfigurationError(
            "No profile credentials found to generate password CSV."
        )

    # 1. Tentukan path file target passwords.csv
    if output_all_dir:
        target_file = Path(output_all_dir).expanduser().resolve() / "passwords.csv"
    elif output_file:
        target_file = Path(output_file).expanduser().resolve()
    elif csv_path and str(csv_path).endswith(".csv") and not Path(csv_path).is_file():
        target_file = Path(csv_path).expanduser().resolve()
    else:
        target_file = (Path.cwd() / "passwords.csv").resolve()

    rows: list[list[str]] = [list(PASSWORD_CSV_HEADER)]
    seen_entries: set[tuple[str, str]] = set()

    def add_entry(username: str, password: str, site: str) -> None:
        u = username.strip()
        p = password.strip()
        s = _resolve_url(site, u)
        pair_key = (u, _normalize_site(s))
        if u and p and pair_key not in seen_entries:
            seen_entries.add(pair_key)
            rows.append([u, p, s, ""])

    # 2. Baca semua password dari database profil Brave
    for u, p, s in _extract_browser_logins(
        Path(user_data_dir) if user_data_dir else None
    ):
        add_entry(u, p, s)

    # 3. Merge password dari file CSV sumber (csv_path atau target_file yang sudah ada)
    sources: list[Path] = []
    if csv_path and Path(csv_path).is_file():
        sources.append(Path(csv_path).resolve())
    elif target_file.is_file():
        sources.append(target_file)

    for src in sources:
        try:
            for c in load_profile_credentials_from_csv(src).values():
                add_entry(
                    c.get("username", ""), c.get("password", ""), c.get("url", "")
                )
        except (csv.Error, UnicodeDecodeError, OSError, ConfigurationError) as exc:
            logger.warning(
                "Could not load credentials from source file during export",
                source=str(src),
                error=str(exc),
            )

    # 4. Merge creds jika diberikan langsung (misal dari input pemanggil)
    if creds:
        for name, c in creds.items():
            validate_profile_name(name)
            add_entry(c.get("username", ""), c.get("password", ""), c.get("url", ""))

    if len(rows) <= 1:
        raise ConfigurationError(
            "No profile credentials found to generate password CSV."
        )

    header = rows[0]
    data_rows = sort_password_rows(rows[1:])
    rows = [header] + data_rows

    _atomic_write_csv(target_file, rows)
    written_count = len(rows) - 1

    logger.info(
        "Exported passwords.csv",
        total_accounts=written_count,
        path=str(target_file),
    )

    return {
        "total_accounts": written_count,
        "passwords_csv": str(target_file),
    }
