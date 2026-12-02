"""Dogfood: password exporter handles missing profile directory gracefully."""

from __future__ import annotations

from modules.password.src.capabilities_password_exporter import PasswordExporter


class TestPasswordExporterDogfood:
    def test_instantiates_and_exports_with_no_profiles(self, tmp_path) -> None:
        exporter = PasswordExporter()
        result = exporter.export_password_csvs(
            output_all_dir=str(tmp_path / "no-such-dir"),
        )
        assert isinstance(result, dict)
