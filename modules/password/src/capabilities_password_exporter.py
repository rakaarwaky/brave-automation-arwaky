"""Native Brave Password Manager CSV Exporter Capability."""
from __future__ import annotations

import contextlib
import csv
import os
import tempfile
import warnings
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from modules.shared.src.contract_password_protocol import IPasswordExporterProtocol
from modules.shared.src.taxonomy_common_error import ConfigurationError
from modules.shared.src.taxonomy_common_vo import ProfileCreds
from modules.shared.src.utility_common_fs import ensure_private_dir
from modules.shared.src.utility_common_logger import logger
from modules.shared.src.utility_profile_credential import (
    load_profile_credentials_from_csv,
    validate_profile_name,
)

_CSV_HEADER = ["name", "url", "username", "password", "note"]
_DEFAULT_URL = "https://accounts.google.com"


# ─── Block 1: Class Definition & Constructor ──────────────
class PasswordExporter(IPasswordExporterProtocol):
    """Capability implementing native password manager CSV export."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
    def export_password_csvs(
        self,
        creds: Mapping[str, ProfileCreds] | None = None,
        output_all_dir: Path | str = "password_manager",
        output_profile_dir: Path | str = "profile_passwords",
        csv_path: Path | str | None = None,
    ) -> dict[str, Any]:
        return export_password_csvs(
            creds=creds,
            output_all_dir=output_all_dir,
            output_profile_dir=output_profile_dir,
            csv_path=csv_path,
        )

    def generate_password_csvs(
        self,
        *args: Any,
        **kwargs: Any,
    ) -> dict[str, Any]:
        return generate_password_csvs(*args, **kwargs)

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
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
            fallback_url=_DEFAULT_URL,
        )
    return _DEFAULT_URL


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


def _write_consolidated_csv(
    credentials: Mapping[str, ProfileCreds], all_csv_path: Path
) -> None:
    """Write the consolidated passwords.csv file."""
    rows: list[list[str]] = [_CSV_HEADER]
    for name, c in credentials.items():
        if not c.get("password"):
            logger.warning("Skipping export for profile with empty password", profile=name)
            continue
        if not c.get("username"):
            logger.warning("Skipping export for profile with empty username", profile=name)
            continue

        url = _resolve_url(c.get("url"), name)
        rows.append([f"Google ({name})", url, c["username"], c["password"], ""])

    _atomic_write_csv(all_csv_path, rows)


def export_password_csvs(
    creds: Mapping[str, ProfileCreds] | None = None,
    output_all_dir: Path | str = "password_manager",
    csv_path: Path | str | None = None,
) -> dict[str, Any]:
    """Generate and export a single passwords.csv from profile credentials."""
    if creds is not None:
        credentials = creds
    elif csv_path is not None:
        credentials = load_profile_credentials_from_csv(csv_path)
    else:
        target_csv = Path("profile.csv")
        if target_csv.is_file():
            credentials = load_profile_credentials_from_csv(target_csv)
        else:
            raise ConfigurationError(
                "No profile credentials found to generate password CSV. Please provide profile.csv or specify --csv."
            )

    if not credentials:
        raise ConfigurationError("No profile credentials found to generate password CSV.")

    out_dir = Path(str(output_all_dir)).resolve()
    ensure_private_dir(out_dir)

    csv_path = out_dir / "passwords.csv"
    _write_consolidated_csv(credentials, csv_path)

    logger.info(
        "Generated passwords.csv",
        total_accounts=len(credentials),
        path=str(csv_path),
    )

    return {
        "total_accounts": len(credentials),
        "passwords_csv": str(csv_path),
    }


def generate_password_csvs(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """Backwards compatibility alias for export_password_csvs."""
    warnings.warn(
        "generate_password_csvs is deprecated. Use export_password_csvs instead.",
        DeprecationWarning,
        stacklevel=2,
    )
    return export_password_csvs(*args, **kwargs)
