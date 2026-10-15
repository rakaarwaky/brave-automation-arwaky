"""Browser Profile Exporter Capability.

Exports discovered Brave/Chromium profiles and merges them into profile.csv.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Any

from modules.shared.src.profile.contract_profile_protocol import (
    IProfileExporterProtocol,
)
from modules.shared.src.taxonomy_common_error import ConfigurationError
from modules.shared.src.utility_common_fs import write_private_text
from modules.shared.src.utility_common_logger import logger
from modules.shared.src.utility_profile_credential import (
    load_profile_credentials_from_csv,
    sort_profile_records,
    validate_profile_name,
)
from modules.shared.src.utility_profile_discovery import (
    browser_user_data_dir,
    discover_profiles,
    get_existing_brave_profiles,
)


# ─── Block 1: Class Definition & Constructor ──────────────
class ProfileExporter(IProfileExporterProtocol):
    """Capability implementing browser profile export to profile.csv."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
    def export_profiles(
        self,
        output_path: Path | str | None = None,
        user_data_dir: Path | str | None = None,
        browser_type: str = "brave",
    ) -> dict[str, Any]:
        """Export discovered profiles to profile.csv format."""
        target_path = (
            Path(output_path).expanduser() if output_path else Path("profile.csv")
        )
        base = (
            Path(user_data_dir)
            if user_data_dir
            else browser_user_data_dir(browser_type)
        )

        existing_creds: dict[str, Any] = {}
        if target_path.is_file():
            try:
                existing_creds = load_profile_credentials_from_csv(target_path)
            except ConfigurationError:
                existing_creds = {}

        discovered = discover_profiles(base)
        profile_folders = get_existing_brave_profiles(base, browser_type)

        all_profiles: list[dict[str, str]] = []
        seen_names: set[str] = set()

        for folder in profile_folders:
            attrs = discovered.get(folder, {})
            display_name = attrs.get("name") or folder
            user_email = attrs.get("user_name") or ""

            try:
                clean_name = validate_profile_name(display_name)
            except ConfigurationError:
                try:
                    clean_name = validate_profile_name(folder)
                except ConfigurationError:
                    continue

            lowered = clean_name.lower()
            if lowered in seen_names:
                continue
            seen_names.add(lowered)

            matched_cred = existing_creds.get(clean_name) or existing_creds.get(folder)
            username = matched_cred["username"] if matched_cred else user_email
            password = matched_cred["password"] if matched_cred else ""

            all_profiles.append(
                {
                    "profile": clean_name,
                    "username": username,
                    "password": password,
                }
            )

        for name, cred in existing_creds.items():
            if name.lower() not in seen_names:
                seen_names.add(name.lower())
                all_profiles.append(
                    {
                        "profile": name,
                        "username": cred["username"],
                        "password": cred["password"],
                    }
                )

        all_profiles = sort_profile_records(all_profiles)

        output_io = io.StringIO()
        fieldnames = ["no", "profile", "username", "password"]
        writer = csv.DictWriter(output_io, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()

        for idx, row in enumerate(all_profiles, start=1):
            writer.writerow(
                {
                    "no": str(idx),
                    "profile": row["profile"],
                    "username": row["username"],
                    "password": row["password"],
                }
            )

        write_private_text(target_path, output_io.getvalue())
        logger.info(
            "Exported profiles successfully",
            target=str(target_path),
            total_profiles=len(all_profiles),
        )

        return {
            "status": "success",
            "target_file": str(target_path),
            "total_profiles": len(all_profiles),
            "profiles": [p["profile"] for p in all_profiles],
        }

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def __repr__(self) -> str:
        return "ProfileExporter()"
