"""Dogfood: profile exporter runs against a non-existent user data dir without crashing."""

from __future__ import annotations

from pathlib import Path

from modules.profile.src.capabilities_profile_exporter import ProfileExporter


class TestProfileExporterDogfood:
    def test_export_with_missing_user_data_dir(self, tmp_path: Path) -> None:
        result = ProfileExporter().export_profiles(
            output_path=str(tmp_path / "out.csv"),
            user_data_dir=str(tmp_path / "no-such-dir"),
            browser_type="brave",
        )
        assert isinstance(result, dict)
