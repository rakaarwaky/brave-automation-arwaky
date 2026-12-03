"""Credential listing capability for configured password sources."""

from __future__ import annotations

import importlib as _importlib
from collections.abc import Mapping
from pathlib import Path

from modules.shared.src.taxonomy_common_vo import ProfileCreds
from modules.shared.src.utility_common_logger import logger

# `modules.9router` begins with a digit, so it cannot be imported with
# literal ``from`` syntax.  Resolve imports via importlib.
_nr_cred_mod = _importlib.import_module(
    "modules.feature_9router.src.utility_profile_credential"
)
load_profile_credentials_from_csv = _nr_cred_mod.load_profile_credentials_from_csv
parse_profile_credentials = _nr_cred_mod.parse_profile_credentials

from .contract_password_protocol import (
    IPasswordListerProtocol,
)


# ─── Block 1: Module Declaration ─────────────────────────────
class PasswordLister(IPasswordListerProtocol):
    """Capability that loads configured credentials from CSV or environment."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Module Contract ─────────────────────────────
    def list_credentials(
        self,
        csv_path: Path | str | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> dict[str, ProfileCreds]:
        target_csv = csv_path or "passwords.csv"
        csv_file = Path(target_csv).expanduser()
        if csv_file.is_file():
            return load_profile_credentials_from_csv(csv_file)
        if csv_path:
            logger.warning(
                "Specified credential CSV file not found", path=str(csv_file)
            )
        else:
            alt_file = Path("profile.csv").expanduser()
            if alt_file.is_file():
                return load_profile_credentials_from_csv(alt_file)
        return parse_profile_credentials(environ)

    # ─── Block 3: Module Helpers ─────────────────────────────
    def __repr__(self) -> str:
        return "PasswordLister()"


def list_credentials(
    csv_path: Path | str | None = None,
    environ: Mapping[str, str] | None = None,
) -> dict[str, ProfileCreds]:
    """Load configured credentials from CSV or environment."""
    return PasswordLister().list_credentials(csv_path=csv_path, environ=environ)
