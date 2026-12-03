"""
Unit tests for Native Chromium Password Manager CSV generation and import.
"""

from __future__ import annotations

import csv
import stat
from pathlib import Path

import pytest

from modules.password import (
    export_password_csvs,
    import_password_csv,
)
from modules.shared import ConfigurationError, ProfileCreds


class TestPasswordCSVGeneration:
    """Test generating native Chromium password manager CSV files."""

    def test_export_password_csvs_success(self, tmp_path: Path) -> None:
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

        result = export_password_csvs(
            creds=creds,
            output_all_dir=all_dir,
        )

        assert result["total_accounts"] == 2
        all_csv = Path(result["passwords_csv"])
        assert all_csv.is_file()

        # Check passwords.csv contents strictly adhere to Chromium native schema
        with open(all_csv, newline="", encoding="utf-8") as f:
            reader = list(csv.reader(f))
            assert reader[0] == ["username", "password", "sites", "note"]
            assert len(reader) == 3
            assert reader[1] == [
                "arwaky001@gmail.com",
                "secret_password_1",
                "https://accounts.google.com",
                "",
            ]
            assert reader[2] == [
                "arwaky002@gmail.com",
                "secret_password_2",
                "https://accounts.google.com",
                "",
            ]

        # Check permissions (0700 dir, 0600 file)
        assert stat.S_IMODE(all_dir.stat().st_mode) == 0o700
        assert stat.S_IMODE(all_csv.stat().st_mode) == 0o600

    def test_export_password_csvs_skips_empty_password_or_user(
        self, tmp_path: Path
    ) -> None:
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
        )

        assert result["total_accounts"] == 1

    def test_export_password_csvs_rejects_path_traversal(self, tmp_path: Path) -> None:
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
            )

    def test_export_password_csvs_empty_raises_error(self, tmp_path: Path) -> None:
        with pytest.raises(ConfigurationError, match="No profile credentials found"):
            export_password_csvs(
                creds={},
                output_all_dir=tmp_path / "all",
            )

    def test_export_passwords_from_csv_path(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "custom_profile.csv"
        csv_file.write_text(
            "no,profile,username,password\n"
            "1,arwaky01,test1@gmail.com,pass123\n"
            "2,arwaky02,test2@gmail.com,pass456\n",
            encoding="utf-8",
        )
        all_dir = tmp_path / "all_dir"
        res = export_password_csvs(
            csv_path=csv_file,
            output_all_dir=all_dir,
        )
        assert res["total_accounts"] == 2
        assert (all_dir / "passwords.csv").is_file()


class TestPasswordCSVImport:
    """Test importing and parsing Chromium password manager CSV files."""

    def test_import_password_csv_success(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "passwords.csv"
        csv_file.write_text(
            "username,password,sites,note\n"
            "testuser@gmail.com,mypassword123,https://accounts.google.com,\n",
            encoding="utf-8",
        )

        creds = import_password_csv(csv_file, sync_profiles=False)
        assert len(creds) == 1
        assert "testuser" in creds
        assert creds["testuser"]["username"] == "testuser@gmail.com"
        assert creds["testuser"]["password"] == "mypassword123"
        assert creds["testuser"]["url"] == "https://accounts.google.com"

    def test_import_password_csv_three_columns_success(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "passwords_3col.csv"
        csv_file.write_text(
            "username,password,sites\n"
            "testuser@gmail.com,mypassword123,https://accounts.google.com\n",
            encoding="utf-8",
        )

        creds = import_password_csv(csv_file, sync_profiles=False)
        assert len(creds) == 1
        assert "testuser" in creds

    def test_import_password_csv_rejects_duplicate_names(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "duplicate.csv"
        csv_file.write_text(
            "username,password,sites,note\n"
            "user1@gmail.com,pass1,https://accounts.google.com,\n"
            "user1@gmail.com,pass2,https://accounts.google.com,\n",
            encoding="utf-8",
        )
        with pytest.raises(ConfigurationError, match="Duplicate entry name"):
            import_password_csv(csv_file, sync_profiles=False)

    def test_import_password_csv_skips_empty_fields(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "empty_fields.csv"
        csv_file.write_text(
            "username,password,sites,note\n"
            "valid@gmail.com,pass,https://accounts.google.com,\n"
            ",pass,https://accounts.google.com,\n"
            "nopass@gmail.com,,https://accounts.google.com,\n",
            encoding="utf-8",
        )
        creds = import_password_csv(csv_file, sync_profiles=False)
        assert len(creds) == 1
        assert "valid" in creds

    def test_import_password_csv_missing_file(self, tmp_path: Path) -> None:
        with pytest.raises(ConfigurationError, match="not found"):
            import_password_csv(tmp_path / "non_existent.csv", sync_profiles=False)

    def test_import_password_csv_invalid_header(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "bad.csv"
        csv_file.write_text("col1,col2,col3\nval1,val2,val3\n", encoding="utf-8")

        with pytest.raises(ConfigurationError, match="Invalid CSV header"):
            import_password_csv(csv_file, sync_profiles=False)

    def test_import_password_csv_size_limit(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from modules.password.src import importer

        csv_file = tmp_path / "large.csv"
        csv_file.write_text("username,password,sites\n", encoding="utf-8")
        monkeypatch.setattr(importer, "PASSWORD_MAX_CSV_SIZE_BYTES", 10)

        with pytest.raises(ConfigurationError, match="exceeds maximum allowed size"):
            import_password_csv(csv_file, sync_profiles=False)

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
        )
        password_csv = Path(res["passwords_csv"])
        imported = import_password_csv(password_csv, sync_profiles=False)

        assert "user+test" in imported
        assert imported["user+test"]["username"] == "user+test@gmail.com"
        assert imported["user+test"]["password"] == 'P@ssw0rd!,"#%^&*()_+{}:"<>?~`🚀🔑'

    def test_load_profile_credentials_from_csv_types(self, tmp_path: Path) -> None:
        import importlib as _importlib

        _nr_cred_mod = _importlib.import_module(
            "modules.feature_9router.src.utility_profile_credential"
        )
        load_profile_credentials_from_csv = _nr_cred_mod.load_profile_credentials_from_csv

        # 1. profile.csv format (profile, username, password)
        f1 = tmp_path / "prof.csv"
        f1.write_text(
            "no,profile,username,password\n1,p1,u1@gmail.com,secret\n", encoding="utf-8"
        )
        creds1 = load_profile_credentials_from_csv(f1)
        assert "p1" in creds1
        assert creds1["p1"]["username"] == "u1@gmail.com"

        # 2. passwords.csv format (username, password, sites, note)
        f2 = tmp_path / "pwd.csv"
        f2.write_text(
            "username,password,sites,note\nu2@gmail.com,pass2,https://accounts.google.com,\n",
            encoding="utf-8",
        )
        creds2 = load_profile_credentials_from_csv(f2)
        assert "u2" in creds2
        assert creds2["u2"]["username"] == "u2@gmail.com"


class TestPasswordCryptoAndSync:
    """Test password encryption, decryption, and cross-profile Login Data sync."""

    def test_encrypt_decrypt_roundtrip(self) -> None:
        from modules.password.src.utility_password_crypto import (
            decrypt_brave_password,
            encrypt_brave_password,
        )

        test_key = b"0123456789abcdef"
        test_pass = "MySecretP@ssw0rd123!"

        enc = encrypt_brave_password(test_pass, key=test_key)
        assert enc.startswith(b"v11")

        dec = decrypt_brave_password(enc, key=test_key)
        assert dec == test_pass

    def test_sync_credentials_across_multiple_profiles(self, tmp_path: Path) -> None:
        import sqlite3

        from modules.password.src.utility_password_crypto import (
            decrypt_brave_password,
            sync_credentials_to_profile_logins,
        )

        test_key = b"0123456789abcdef"
        prof1_dir = tmp_path / "Default"
        prof2_dir = tmp_path / "arwaky001"
        prof3_dir = tmp_path / "arwaky002"

        prof1_dir.mkdir(parents=True)
        prof2_dir.mkdir(parents=True)
        prof3_dir.mkdir(parents=True)

        creds: dict[str, ProfileCreds] = {
            "user1": {
                "username": "user1@gmail.com",
                "password": "PasswordOne!",
                "url": "https://accounts.google.com",
            },
            "user2": {
                "username": "user2@gmail.com",
                "password": "PasswordTwo!",
                "url": "https://github.com",
            },
        }

        updated = sync_credentials_to_profile_logins(
            profile_dirs=[prof1_dir, prof2_dir, prof3_dir],
            creds=creds,
            key=test_key,
        )

        assert len(updated) == 3
        assert set(updated) == {"Default", "arwaky001", "arwaky002"}

        # Verify every profile received both logins correctly encrypted
        for p_dir in [prof1_dir, prof2_dir, prof3_dir]:
            db_path = p_dir / "Login Data"
            assert db_path.is_file()
            conn = sqlite3.connect(str(db_path))
            rows = conn.execute(
                "SELECT username_value, password_value, origin_url FROM logins ORDER BY username_value"
            ).fetchall()
            conn.close()

            assert len(rows) == 2
            assert rows[0][0] == "user1@gmail.com"
            assert decrypt_brave_password(rows[0][1], test_key) == "PasswordOne!"
            assert rows[0][2] == "https://accounts.google.com/"

            assert rows[1][0] == "user2@gmail.com"
            assert decrypt_brave_password(rows[1][1], test_key) == "PasswordTwo!"
            assert rows[1][2] == "https://github.com/"


class TestPasswordReset:
    """Test resetting/wiping passwords across all profiles."""

    def test_reset_passwords_wipes_logins(self, tmp_path: Path) -> None:
        import sqlite3

        from modules.password.src.capabilities_password_reset import reset_all_passwords
        from modules.password.src.utility_password_crypto import (
            sync_credentials_to_profile_logins,
        )

        user_data = tmp_path / "user_data"
        prof1 = user_data / "Default"
        prof2 = user_data / "arwaky001"
        prof1.mkdir(parents=True)
        prof2.mkdir(parents=True)

        creds: dict[str, ProfileCreds] = {
            "user1": {
                "username": "user1@gmail.com",
                "password": "pw1",
                "url": "https://accounts.google.com",
            },
        }
        sync_credentials_to_profile_logins([prof1, prof2], creds)

        # Confirm logins exist
        for p in [prof1, prof2]:
            conn = sqlite3.connect(str(p / "Login Data"))
            count = conn.execute("SELECT count(*) FROM logins").fetchone()[0]
            conn.close()
            assert count == 1

        # Reset all passwords
        res = reset_all_passwords(user_data_dir=user_data)
        assert res["total_deleted"] == 2
        assert res["profiles_reset"] == 2

        # Confirm logins are wiped
        for p in [prof1, prof2]:
            conn = sqlite3.connect(str(p / "Login Data"))
            count = conn.execute("SELECT count(*) FROM logins").fetchone()[0]
            conn.close()
            assert count == 0


class TestPasswordAlphabeticalSorting:
    """Test that password import and export are sorted alphabetically by sites (A-Z)."""

    def test_export_password_csvs_sorted_alphabetically_by_sites(
        self, tmp_path: Path
    ) -> None:
        creds: dict[str, ProfileCreds] = {
            "user_z": {
                "username": "z_user@gmail.com",
                "password": "pw_z",
                "url": "https://z-site.com",
            },
            "user_a": {
                "username": "a_user@gmail.com",
                "password": "pw_a",
                "url": "https://a-site.com",
            },
            "user_m": {
                "username": "m_user@gmail.com",
                "password": "pw_m",
                "url": "https://m-site.com",
            },
            "user_a2": {
                "username": "a2_user@gmail.com",
                "password": "pw_a2",
                "url": "https://a-site.com",
            },
        }

        all_dir = tmp_path / "all_dir"
        result = export_password_csvs(creds=creds, output_all_dir=all_dir)
        csv_file = Path(result["passwords_csv"])

        with open(csv_file, newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))

        header = rows[0]
        data_rows = rows[1:]

        assert header == ["username", "password", "sites", "note"]
        # Sites should be ordered: a-site.com (two entries, secondary sorted by username), m-site.com, z-site.com
        assert data_rows[0][2] == "https://a-site.com"
        assert data_rows[0][0] == "a2_user@gmail.com"
        assert data_rows[1][2] == "https://a-site.com"
        assert data_rows[1][0] == "a_user@gmail.com"
        assert data_rows[2][2] == "https://m-site.com"
        assert data_rows[3][2] == "https://z-site.com"

    def test_import_password_csv_sorts_by_sites(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "test_passwords.csv"
        csv_file.write_text(
            "username,password,sites,note\n"
            "z_user@gmail.com,passZ,https://z-site.com,\n"
            "a_user@gmail.com,passA,https://a-site.com,\n"
            "m_user@gmail.com,passM,https://m-site.com,\n",
            encoding="utf-8",
        )

        creds = import_password_csv(csv_path=csv_file, sync_profiles=False)
        site_list = [c["url"] for c in creds.values()]
        assert site_list == [
            "https://a-site.com",
            "https://m-site.com",
            "https://z-site.com",
        ]
