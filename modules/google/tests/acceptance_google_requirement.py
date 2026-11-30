"""
Acceptance test: FR-GOOGLE-001 — load_profiles_from_csv validation contract.

Proves the CSV column-validation business rule stated in the FRD.
"""

from __future__ import annotations

import pytest
from modules.google.src.capabilities_google_login import GoogleLoginAutomation

from modules.shared.src.common.taxonomy_common_error import ConfigurationError


class TestGoogleCSVAcceptance:
    """Validate the documented CSV loading behaviour of the login capability."""

    def test_missing_file_raises_configuration_error(self, tmp_path) -> None:
        login = GoogleLoginAutomation()
        with pytest.raises(ConfigurationError):
            login.load_profiles_from_csv(tmp_path / "missing.csv")

    def test_headerless_csv_raises_configuration_error(self, tmp_path) -> None:
        login = GoogleLoginAutomation()
        csv_path = tmp_path / "profile.csv"
        csv_path.write_text("", encoding="utf-8")
        with pytest.raises(ConfigurationError):
            login.load_profiles_from_csv(csv_path)

    def test_wellformed_csv_returns_rows(self, tmp_path) -> None:
        login = GoogleLoginAutomation()
        csv_path = tmp_path / "profile.csv"
        csv_path.write_text(
            "profile,username,password\n"
            "Default,alice@example.com,secret\n",
            encoding="utf-8",
        )
        rows = login.load_profiles_from_csv(csv_path)
        assert len(rows) == 1
        assert rows[0]["username"] == "alice@example.com"
