"""Native Brave Password Manager CSV Importer Capability."""
from __future__ import annotations

import csv
from pathlib import Path

from modules.shared.src.contract_password_protocol import IPasswordImporterProtocol
from modules.shared.src.taxonomy_common_error import ConfigurationError
from modules.shared.src.taxonomy_common_vo import ProfileCreds
from modules.shared.src.utility_common_logger import logger

# Maximum allowed CSV file size to prevent memory exhaustion (50 MB)
MAX_CSV_SIZE_BYTES = 50 * 1024 * 1024


# ─── Block 1: Class Definition & Constructor ──────────────
class PasswordImporter(IPasswordImporterProtocol):
    """Capability implementing native password manager CSV import."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
    def import_password_csv(self, csv_path: Path | str) -> dict[str, ProfileCreds]:
        return import_password_csv(csv_path)

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def __repr__(self) -> str:
        return "PasswordImporter()"



def import_password_csv(csv_path: Path | str) -> dict[str, ProfileCreds]:
    """Import and parse a Chromium password CSV file."""
    path = Path(csv_path).resolve()
    if not path.is_file():
        raise ConfigurationError(
            f"Password CSV file not found: {path}. Ensure the file exists and the path is correct."
        )

    file_size = path.stat().st_size
    if file_size > MAX_CSV_SIZE_BYTES:
        raise ConfigurationError(
            f"Password CSV file exceeds maximum allowed size ({MAX_CSV_SIZE_BYTES} bytes): {path} ({file_size} bytes)."
        )

    creds: dict[str, ProfileCreds] = {}
    skipped_rows = 0

    with open(path, "r", newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        try:
            header = next(reader)
        except StopIteration:
            raise ConfigurationError(
                f"Password CSV file is empty: {path}. Please provide a valid CSV file."
            ) from None

        expected_header = ["name", "url", "username", "password", "note"]
        normalized_header = [h.strip().lower() for h in header if h is not None]

        if len(normalized_header) < 4 or normalized_header[:4] != expected_header[:4]:
            raise ConfigurationError(
                f"Invalid CSV header: {header}. Expected format: name,url,username,password[,note]"
            )

        for row_idx, row in enumerate(reader, start=2):
            if not row or len(row) < 4:
                skipped_rows += 1
                continue

            name = row[0].strip()
            url = row[1].strip()
            username = row[2].strip()
            password = row[3].strip()

            if not name:
                logger.warning("Skipping row with empty name in CSV", line=row_idx, file=str(path))
                skipped_rows += 1
                continue

            if not username or not password:
                logger.warning(
                    "Skipping row with empty username or password in CSV",
                    line=row_idx,
                    name=name,
                    file=str(path),
                )
                skipped_rows += 1
                continue

            if name in creds:
                raise ConfigurationError(
                    f"Duplicate entry name '{name}' detected at line {row_idx} in CSV: {path}."
                )

            creds[name] = ProfileCreds(
                username=username,
                password=password,
                url=url,
            )

    logger.info(
        "Imported passwords from CSV",
        count=len(creds),
        skipped_rows=skipped_rows,
        path=str(path),
    )
    return creds
