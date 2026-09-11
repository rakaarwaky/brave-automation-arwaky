"""
Unit tests for Native Password Manager CSV generation and import.
"""
from __future__ import annotations

import csv
import stat
from pathlib import Path

import pytest

from modules.password import (
    export_password_csvs,
    generate_password_csvs,
    import_password_csv,
)
from modules.shared import ConfigurationError, ProfileCreds


class TestPasswordCSVGeneration:
    """Test generating native Chromium password manager CSV files."""

    def test_generate_password_csvs_success(self, tmp_path: Path) -> None:
        creds: dict[str, ProfileCreds] = {
            "arwaky001": {
                "username": "arwaky001@gmail.com",
                "password": "secret_password_1",
                "url": "https://accounts.google.com",
            },
            "arwaky002": {
                "username": "arwaky002@gmail.com",
                "password": "secret_password_2",
                "url": "",  # should fallback to default
            },
        }

        all_dir = tmp_path / "all_dir"
        profile_dir = tmp_path / "profile_dir"

        result = export_password_csvs(
            creds=creds,
            output_all_dir=all_dir,
            output_profile_dir=profile_dir,
        )

        assert result["total_accounts"] == 2
        all_csv = Path(result["consolidated_csv"])
        assert all_csv.is_file()

        # Check consolidated CSV contents
        with open(all_csv, newline="", encoding="utf-8") as f:
            reader = list(csv.reader(f))
            assert reader[0] == ["name", "url", "username", "password", "note"]
            assert len(reader) == 3
            assert reader[1] == ["Google (arwaky001)", "https://accounts.google.com", "arwaky001@gmail.com", "secret_password_1", ""]
            assert reader[2] == ["Google (arwaky002)", "https://accounts.google.com", "arwaky002@gmail.com", "secret_password_2", ""]

        # Check per-profile CSV contents
        assert len(result["profile_csvs"]) == 2
        p1_csv = profile_dir / "arwaky001.csv"
        assert p1_csv.is_file()
        with open(p1_csv, newline="", encoding="utf-8") as f:
            reader = list(csv.reader(f))
            assert reader[0] == ["name", "url", "username", "password", "note"]
            assert reader[1] == ["Google", "https://accounts.google.com", "arwaky001@gmail.com", "secret_password_1", ""]

        # Check permissions (0700 dir, 0600 file)
        assert stat.S_IMODE(all_dir.stat().st_mode) == 0o700
        assert stat.S_IMODE(profile_dir.stat().st_mode) == 0o700
        assert stat.S_IMODE(all_csv.stat().st_mode) == 0o600
        assert stat.S_IMODE(p1_csv.stat().st_mode) == 0o600

    def test_generate_password_csvs_skips_empty_password_or_user(self, tmp_path: Path) -> None:
        creds: dict[str, ProfileCreds] = {
            "valid_user": {
                "username": "user@gmail.com",
                "password": "valid_pass",
                "url": "https://accounts.google.com",
            },
            "empty_pass": {
                "username": "nopass@gmail.com",
                "password": "",
                "url": "https://accounts.google.com",
            },
            "empty_user": {
                "username": "",
                "password": "some_password",
                "url": "https://accounts.google.com",
            },
        }

        result = export_password_csvs(
            creds=creds,
            output_all_dir=tmp_path / "all",
            output_profile_dir=tmp_path / "prof",
        )

        assert result["total_accounts"] == 1
        assert len(result["profile_csvs"]) == 1

    def test_generate_password_csvs_rejects_path_traversal(self, tmp_path: Path) -> None:
        creds: dict[str, ProfileCreds] = {
            "../../malicious": {
                "username": "hacker@gmail.com",
                "password": "evil",
                "url": "https://accounts.google.com",
            }
        }
        with pytest.raises(ConfigurationError):
            export_password_csvs(
                creds=creds,
                output_all_dir=tmp_path / "all",
                output_profile_dir=tmp_path / "prof",
            )

    def test_generate_password_csvs_empty_raises_error(self, tmp_path: Path) -> None:
        with pytest.raises(ConfigurationError, match="No profile credentials found"):
            export_password_csvs(
                creds={},
                output_all_dir=tmp_path / "all",
                output_profile_dir=tmp_path / "prof",
            )


class TestPasswordCSVImport:
    """Test importing and parsing Chromium password manager CSV files."""

    def test_import_password_csv_success(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "passwords.csv"
        csv_file.write_text(
            "name,url,username,password,note\n"
            "Google,https://accounts.google.com,testuser@gmail.com,mypassword123,\n",
            encoding="utf-8",
        )

        creds = import_password_csv(csv_file)
        assert len(creds) == 1
        assert "Google" in creds
        assert creds["Google"]["username"] == "testuser@gmail.com"
        assert creds["Google"]["password"] == "mypassword123"
        assert creds["Google"]["url"] == "https://accounts.google.com"

    def test_import_password_csv_four_columns_success(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "passwords_4col.csv"
        csv_file.write_text(
            "name,url,username,password\n"
            "Google,https://accounts.google.com,testuser@gmail.com,mypassword123\n",
            encoding="utf-8",
        )

        creds = import_password_csv(csv_file)
        assert len(creds) == 1
        assert "Google" in creds

    def test_import_password_csv_rejects_duplicate_names(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "duplicate.csv"
        csv_file.write_text(
            "name,url,username,password,note\n"
            "Google,https://accounts.google.com,user1@gmail.com,pass1,\n"
            "Google,https://accounts.google.com,user2@gmail.com,pass2,\n",
            encoding="utf-8",
        )
        with pytest.raises(ConfigurationError, match="Duplicate entry name"):
            import_password_csv(csv_file)

    def test_import_password_csv_skips_empty_fields(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "empty_fields.csv"
        csv_file.write_text(
            "name,url,username,password,note\n"
            "Valid,https://accounts.google.com,valid@gmail.com,pass,\n"
            ",https://accounts.google.com,noname@gmail.com,pass,\n"
            "NoPass,https://accounts.google.com,nopass@gmail.com,,\n"
            "NoUser,https://accounts.google.com,,pass,\n",
            encoding="utf-8",
        )
        creds = import_password_csv(csv_file)
        assert len(creds) == 1
        assert "Valid" in creds

    def test_import_password_csv_missing_file(self, tmp_path: Path) -> None:
        with pytest.raises(ConfigurationError, match="not found"):
            import_password_csv(tmp_path / "non_existent.csv")

    def test_import_password_csv_invalid_header(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "bad.csv"
        csv_file.write_text("col1,col2,col3\nval1,val2,val3\n", encoding="utf-8")

        with pytest.raises(ConfigurationError, match="Invalid CSV header"):
            import_password_csv(csv_file)

    def test_import_password_csv_size_limit(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        from modules.password.src import importer
        csv_file = tmp_path / "large.csv"
        csv_file.write_text("name,url,username,password\n", encoding="utf-8")
        monkeypatch.setattr(importer, "MAX_CSV_SIZE_BYTES", 10)

        with pytest.raises(ConfigurationError, match="exceeds maximum allowed size"):
            import_password_csv(csv_file)

    def test_generate_password_csvs_emits_deprecation_warning(self, tmp_path: Path) -> None:
        creds: dict[str, ProfileCreds] = {
            "p1": {
                "username": "p1@gmail.com",
                "password": "pass",
                "url": "https://accounts.google.com",
            }
        }
        with pytest.deprecated_call():
            generate_password_csvs(
                creds=creds,
                output_all_dir=tmp_path / "all",
                output_profile_dir=tmp_path / "prof",
            )

    def test_special_characters_and_unicode_roundtrip(self, tmp_path: Path) -> None:
        creds: dict[str, ProfileCreds] = {
            "special_profile": {
                "username": "user+test@gmail.com",
                "password": 'P@ssw0rd!,"#%^&*()_+{}:"<>?~`🚀🔑',
                "url": "https://accounts.google.com",
            }
        }
        res = export_password_csvs(
            creds=creds,
            output_all_dir=tmp_path / "all",
            output_profile_dir=tmp_path / "prof",
        )
        profile_csv = Path(res["profile_csvs"][0])
        imported = import_password_csv(profile_csv)

        assert "Google" in imported
        assert imported["Google"]["username"] == "user+test@gmail.com"
        assert imported["Google"]["password"] == 'P@ssw0rd!,"#%^&*()_+{}:"<>?~`🚀🔑'

    def test_export_passwords_from_csv_path(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "custom_profile.csv"
        csv_file.write_text(
            "no,profile,username,password\n"
            "1,arwaky01,test1@gmail.com,pass123\n"
            "2,arwaky02,test2@gmail.com,pass456\n",
            encoding="utf-8",
        )
        all_dir = tmp_path / "all_dir"
        profile_dir = tmp_path / "profile_dir"
        res = export_password_csvs(
            csv_path=csv_file,
            output_all_dir=all_dir,
            output_profile_dir=profile_dir,
        )
        assert res["total_accounts"] == 2
        assert (all_dir / "all_passwords.csv").is_file()
        assert (profile_dir / "arwaky01.csv").is_file()
        assert (profile_dir / "arwaky02.csv").is_file()

    def test_load_profile_credentials_from_csv_types(self, tmp_path: Path) -> None:
        from modules.shared import load_profile_credentials_from_csv

        # 1. profile.csv format
        f1 = tmp_path / "prof.csv"
        f1.write_text("no,profile,username,password\n1,p1,u1@gmail.com,secret\n", encoding="utf-8")
        creds1 = load_profile_credentials_from_csv(f1)
        assert "p1" in creds1
        assert creds1["p1"]["username"] == "u1@gmail.com"

        # 2. passwords.csv format
        f2 = tmp_path / "pwd.csv"
        f2.write_text("name,url,username,password,note\nGoogle (p2),https://accounts.google.com,u2@gmail.com,pass2,\n", encoding="utf-8")
        creds2 = load_profile_credentials_from_csv(f2)
        assert "p2" in creds2
        assert creds2["p2"]["username"] == "u2@gmail.com"


