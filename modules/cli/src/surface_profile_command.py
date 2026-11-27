"""Profile management surface helpers for the baa CLI.

Extracts the profile-related command handlers from `surface_cli_command.py`
to keep that file below the AES301 file-size threshold.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from modules.shared.src.common.taxonomy_common_error import ConfigurationError
from modules.shared.src.common.taxonomy_common_vo import ProfileRequest
from modules.shared.src.common.utility_common_logger import logger
from modules.shared.src.common.utility_profile_credential import (
    load_profile_credentials_from_csv,
)
from modules.shared.src.common.utility_profile_discovery import browser_user_data_dir
from modules.shared.src.profile.contract_profile_aggregate import IProfileAggregate


def cmd_profile_ensure(
    profile_agg: IProfileAggregate,
    args: argparse.Namespace,
) -> None:
    """Create any Brave profile that profile.csv lacks."""
    browser = getattr(args, "browser", "brave")
    base = browser_user_data_dir(browser)
    names = list(args.names) if args.names else None
    csv_path = getattr(args, "csv", None)
    if names is None:
        csv_file = Path(csv_path).expanduser() if csv_path else Path("profile.csv")
        if not csv_file.is_file():
            raise ConfigurationError(
                f"No profile entries found. File {csv_file} does not exist."
            )
        names = list(load_profile_credentials_from_csv(csv_file).keys())
    if not names:
        raise ConfigurationError(
            f"No profile entries found. Provide {csv_path or 'profile.csv'} or pass names explicitly."
        )
    logger.info(
        f"Ensuring {browser.title()} profiles",
        user_data_dir=str(base),
        requested=len(names),
    )

    # --strict: run reconcile as a pre-flight before ensuring.
    strict = getattr(args, "strict", False)
    prune = getattr(args, "prune", False)
    auto_fix = getattr(args, "auto_fix", False)
    if strict:
        res = profile_agg.execute(
            ProfileRequest(
                op="reconcile_profiles",
                csv_path=csv_path,
                user_data_dir=str(base),
                browser_type=browser,
                dry_run=True,
                prune=False,
                auto_fix=False,
                force=False,
            )
        ).payload
        drift = res["total_drift"]
        if drift:
            logger.warning(
                f"Drift detected ({drift} profile(s)): "
                f"unknown={len(res['unknown'])} "
                f"missing={len(res['missing'])} "
                f"mismatched={len(res['mismatched'])}"
            )
            if prune or auto_fix:
                logger.info("Remediating drift before ensure")
                remediation = profile_agg.execute(
                    ProfileRequest(
                        op="reconcile_profiles",
                        csv_path=csv_path,
                        user_data_dir=str(base),
                        browser_type=browser,
                        dry_run=False,
                        prune=prune,
                        auto_fix=auto_fix,
                        force=args.yes,
                    )
                ).payload
                logger.info(
                    "Remediation complete",
                    status=remediation["status"],
                    total_drift=remediation["total_drift"],
                )
            else:
                raise ConfigurationError(
                    "Drift detected and --strict is set. "
                    "Run 'baa profile reconcile --prune --auto-fix' to remediate, "
                    "or re-run with --strict --prune/--auto-fix."
                )

    outcomes = profile_agg.execute(
        ProfileRequest(
            op="ensure_profiles",
            names=tuple(names) if names is not None else None,
            user_data_dir=str(base),
            dry_run=args.dry_run,
            force=args.yes,
            csv_path=csv_path,
        )
    ).payload
    created = [o["dir_name"] for o in outcomes if o["status"] == "created"]
    would = [o["dir_name"] for o in outcomes if o["status"] == "would-create"]
    existing = [o["dir_name"] for o in outcomes if o["status"] == "exists"]
    logger.info(
        "Profile ensure complete",
        created=len(created),
        would_create=len(would),
        existing=len(existing),
    )
    if created:
        logger.info("New profiles created: " + ", ".join(created))
