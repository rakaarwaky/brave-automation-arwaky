"""Credential listing capability for configured password sources."""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from modules.shared.src.contract_password_protocol import IPasswordListerProtocol
from modules.shared.src.taxonomy_common_vo import ProfileCreds
from modules.shared.src.utility_profile_credential import (
    load_profile_credentials_from_csv,
    parse_profile_credentials,
)


class PasswordLister(IPasswordListerProtocol):
    """Capability that loads configured credentials from CSV or environment."""

    def __init__(self) -> None:
        pass

    def list_credentials(
        self,
        csv_path: Path | str | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> dict[str, ProfileCreds]:
        target_csv = csv_path or "passwords.csv"
        csv_file = Path(target_csv).expanduser()
        if csv_file.is_file():
            return load_profile_credentials_from_csv(csv_file)
        if not csv_path:
            alt_file = Path("profile.csv").expanduser()
            if alt_file.is_file():
                return load_profile_credentials_from_csv(alt_file)
        return parse_profile_credentials(environ)

    def __repr__(self) -> str:
        return "PasswordLister()"
