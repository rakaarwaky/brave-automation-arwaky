"""Acceptance: FR-PASSWORD-001 — empty/missing CSV yields no credentials."""

from __future__ import annotations

from modules.password.src.capabilities_password_lister import list_credentials


class TestPasswordAcceptance:
    def test_no_credentials_found_returns_empty(self, tmp_path) -> None:
        assert list_credentials(csv_path=str(tmp_path / "no-such.csv")) == {}
