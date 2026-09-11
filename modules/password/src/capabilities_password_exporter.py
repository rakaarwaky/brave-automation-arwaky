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
    """Write the consolidated all_passwords.csv file."""
    rows: list[list[str]] = [_CSV_HEADER]
    for name, c in credentials.items():
        if not c.get("password"):
            logger.warning("Skipping consolidated export for profile with empty password", profile=name)
            continue
        if not c.get("username"):
            logger.warning("Skipping consolidated export for profile with empty username", profile=name)
            continue

        url = _resolve_url(c.get("url"), name)
        rows.append([f"Google ({name})", url, c["username"], c["password"], ""])

    _atomic_write_csv(all_csv_path, rows)


def _write_per_profile_csvs(
    credentials: Mapping[str, ProfileCreds], profile_dir: Path
) -> list[str]:
    """Write per-profile CSV files and return list of generated paths."""
    per_profile_paths: list[str] = []
    created_files: list[Path] = []
    try:
        for name, c in credentials.items():
            if not c.get("password") or not c.get("username"):
                continue

            safe_name = validate_profile_name(name)
            prof_file = profile_dir / f"{safe_name}.csv"
            if prof_file.resolve().parent != profile_dir.resolve():
                raise ConfigurationError(f"Profile name {name!r} attempts path traversal.")

            url = _resolve_url(c.get("url"), name)
            rows = [
                _CSV_HEADER,
                ["Google", url, c["username"], c["password"], ""],
            ]
            _atomic_write_csv(prof_file, rows)
            created_files.append(prof_file)
            per_profile_paths.append(str(prof_file))
    except Exception:
        for f in created_files:
            if f.exists():
                try:
                    f.unlink()
                except OSError:
                    pass
        raise

    return per_profile_paths



def export_password_csvs(
    creds: Mapping[str, ProfileCreds] | None = None,
    output_all_dir: Path | str = "password_manager",
    output_profile_dir: Path | str = "profile_passwords",
    csv_path: Path | str | None = None,
) -> dict[str, Any]:
    """Generate and export Chromium-standard password CSV files from profile credentials."""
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

    all_dir = Path(str(output_all_dir)).resolve()
    profile_dir = Path(str(output_profile_dir)).resolve()

    ensure_private_dir(all_dir)
    ensure_private_dir(profile_dir)

    all_csv_path = all_dir / "all_passwords.csv"
    try:
        _write_consolidated_csv(credentials, all_csv_path)
        per_profile_paths = _write_per_profile_csvs(credentials, profile_dir)
    except Exception:
        with contextlib.suppress(OSError):
            if all_csv_path.exists():
                all_csv_path.unlink()
        raise

    logger.info(
        "Generated Brave password CSV files",
        total_accounts=len(per_profile_paths),
        total_profiles=len(per_profile_paths),
        all_csv=str(all_csv_path),
        profiles_dir=str(profile_dir),
    )

    return {
        "total_accounts": len(per_profile_paths),
        "total_profiles": len(per_profile_paths),
        "consolidated_csv": str(all_csv_path),
        "all_passwords_csv": str(all_csv_path),
        "profile_csvs": per_profile_paths,
    }


def generate_password_csvs(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """Backwards compatibility alias for export_password_csvs."""
    warnings.warn(
        "generate_password_csvs is deprecated. Use export_password_csvs instead.",
        DeprecationWarning,
        stacklevel=2,
    )
    return export_password_csvs(*args, **kwargs)
