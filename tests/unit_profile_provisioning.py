"""
Unit tests for Brave profile discovery and safe provisioning.
"""

from __future__ import annotations

import fcntl
import importlib as _importlib
import json
import os
import stat
from pathlib import Path
from unittest.mock import patch

import pytest

from modules.profile import (
    USER_DATA_DIR_ENV,
    ProfileExporter,
    brave_is_running,
    brave_user_data_dir,
    browser_user_data_dir,
    candidate_user_data_dirs,
    candidate_user_data_dirs_for_browser,
    discover_profiles,
    ensure_profiles,
    parse_profile_credentials,
    validate_profile_name,
)
from modules.shared import (
    BraveBrowserError,
    ConfigurationError,
    ProfileCreds,
)

_nr_cred_mod = _importlib.import_module(
    "modules.feature_9router.src.utility_profile_credential"
)
sort_credentials_by_site = _nr_cred_mod.sort_credentials_by_site
sort_password_rows = _nr_cred_mod.sort_password_rows
sort_profile_names = _nr_cred_mod.sort_profile_names
sort_profile_records = _nr_cred_mod.sort_profile_records
_nr_guard_mod = _importlib.import_module(
    "modules.feature_9router.src.utility_profile_guard"
)
_socket_live = _nr_guard_mod.socket_live


class TestParseProfileCredentials:
    """Test parsing profile credentials from environment."""

    def test_parse_valid_and_malformed(self, caplog: pytest.LogCaptureFixture) -> None:
        secret_pass = "super_secret_password_123"
        fake_env = {
            "BAA_PROFILE_1": "alice|alice@gmail.com|pass1|https://accounts.google.com",
            "BRAVE_PROFILE_2": "bob|bob@gmail.com|pass2",
            "BAA_PROFILE_MALFORMED": f"charlie|only_two|{secret_pass}",
            "OTHER_VAR": "something_else",
        }
        # In a 2-delimiter string, len(parts) == 3, so that's actually valid: charlie, only_two, pass.
        # Let's test actual malformed: 1 delimiter (len(parts) == 2).
        fake_env["BAA_PROFILE_ACTUAL_MALFORMED"] = f"charlie|{secret_pass}"

        creds = parse_profile_credentials(fake_env)
        assert len(creds) == 3
        assert "alice" in creds
        assert "bob" in creds
        assert "charlie" in creds
        assert creds["alice"]["username"] == "alice@gmail.com"
        assert creds["alice"]["password"] == "pass1"
        assert creds["alice"]["url"] == "https://accounts.google.com"
        assert creds["bob"]["username"] == "bob@gmail.com"
        assert creds["bob"]["password"] == "pass2"
        assert creds["bob"]["url"] == ""

        # Verify secret from malformed config was NOT leaked to logs
        assert secret_pass not in caplog.text

    def test_parse_with_totp_secret(self) -> None:
        fake_env = {
            "BAA_PROFILE_1": "totp_user|user@gmail.com|secretpass|https://accounts.google.com|JBSWY3DPEHPK3PXP",
        }
        creds = parse_profile_credentials(fake_env)
        assert len(creds) == 1
        assert creds["totp_user"]["totp_secret"] == "JBSWY3DPEHPK3PXP"

    def test_parse_empty(self) -> None:
        creds = parse_profile_credentials({})
        assert creds == {}


class TestValidateProfileName:
    """Test profile name validation."""

    def test_valid_names(self) -> None:
        assert validate_profile_name("profile1") == "profile1"
        assert validate_profile_name("arwaky_001") == "arwaky_001"
        assert validate_profile_name("my-profile") == "my-profile"

    def test_empty_name(self) -> None:
        with pytest.raises(ConfigurationError, match="Profile name is empty"):
            validate_profile_name("   ")

    def test_starts_with_dash(self) -> None:
        with pytest.raises(ConfigurationError, match="starts with '-'"):
            validate_profile_name("-flag")

    def test_invalid_path_chars(self) -> None:
        with pytest.raises(ConfigurationError, match="not a safe single directory"):
            validate_profile_name("foo/bar")
        with pytest.raises(ConfigurationError, match="not a safe single directory"):
            validate_profile_name("..")
        with pytest.raises(ConfigurationError, match="not a safe single directory"):
            validate_profile_name(".")

    def test_hidden_and_trailing_dot(self) -> None:
        with pytest.raises(ConfigurationError, match="starts with '.'"):
            validate_profile_name(".hidden_profile")
        with pytest.raises(ConfigurationError, match="ends with '.'"):
            validate_profile_name("profile.")

    def test_unsafe_characters(self) -> None:
        for ch in ("<", ">", ":", '"', "|", "*", "?"):
            with pytest.raises(ConfigurationError, match="contains unsafe characters"):
                validate_profile_name(f"profile{ch}name")

    def test_control_characters(self) -> None:
        with pytest.raises(ConfigurationError, match="contains control characters"):
            validate_profile_name("profile\x00null")
        with pytest.raises(ConfigurationError, match="contains control characters"):
            validate_profile_name("profile\nnewline")
        with pytest.raises(ConfigurationError, match="contains control characters"):
            validate_profile_name("profile\ttab")

    def test_overlong_name(self) -> None:
        long_name = "a" * 256
        with pytest.raises(ConfigurationError, match="exceeds 255 bytes"):
            validate_profile_name(long_name)

    def test_reserved_names(self) -> None:
        for reserved in ("Local State", "SingletonLock", "first run", "lockfile"):
            with pytest.raises(ConfigurationError, match="reserved by Brave/Chromium"):
                validate_profile_name(reserved)


class TestBraveUserDataDir:
    """Test user data dir resolution."""

    def test_override_env(self, tmp_path: Path) -> None:
        custom_path = tmp_path / "brave_user_data"
        with patch.dict(os.environ, {USER_DATA_DIR_ENV: str(custom_path)}):
            assert brave_user_data_dir() == custom_path

    def test_relative_override_raises(self) -> None:
        with (
            patch.dict(os.environ, {USER_DATA_DIR_ENV: "relative/path"}),
            pytest.raises(ConfigurationError, match="must be an absolute path"),
        ):
            brave_user_data_dir()

    def test_override_existing_file_raises(self, tmp_path: Path) -> None:
        file_path = tmp_path / "not_a_dir"
        file_path.write_text("content")
        with (
            patch.dict(os.environ, {USER_DATA_DIR_ENV: str(file_path)}),
            pytest.raises(ConfigurationError, match="exists but is not a directory"),
        ):
            brave_user_data_dir()

    def test_candidate_user_data_dirs_returns_paths(self) -> None:
        candidates = candidate_user_data_dirs()
        assert len(candidates) > 0
        assert all(isinstance(p, Path) for p in candidates)

    def test_multi_browser_candidates_and_resolution(self, tmp_path: Path) -> None:
        for browser in ("brave", "chrome", "chromium", "edge"):
            candidates = candidate_user_data_dirs_for_browser(browser)
            assert len(candidates) > 0
            assert all(isinstance(p, Path) for p in candidates)
            resolved = browser_user_data_dir(browser)
            assert isinstance(resolved, Path)

    def test_unsupported_browser_raises(self) -> None:
        with pytest.raises(ConfigurationError, match="Unsupported browser"):
            candidate_user_data_dirs_for_browser("safari")


class TestEnsureProfiles:
    """Test profile provisioning behavior."""

    def test_dry_run_does_not_modify(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()

        outcomes = ensure_profiles(
            names=["test_profile"],
            user_data_dir=user_data,
            dry_run=True,
            assume_not_running=True,
        )

        assert len(outcomes) == 1
        assert outcomes[0]["name"] == "test_profile"
        assert outcomes[0]["status"] == "would-create"
        assert not (user_data / "test_profile").exists()
        assert not (user_data / "Local State").exists()

    def test_create_and_idempotence(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()

        # Step 1: Create profile
        outcomes = ensure_profiles(
            names=["my_profile"],
            user_data_dir=user_data,
            dry_run=False,
            assume_not_running=True,
        )

        assert len(outcomes) == 1
        assert outcomes[0]["name"] == "my_profile"
        assert outcomes[0]["status"] == "created"

        prof_dir = user_data / "my_profile"
        assert prof_dir.is_dir()
        assert (prof_dir / "Preferences").is_file()

        # Check Local State
        ls_path = user_data / "Local State"
        assert ls_path.is_file()
        state = json.loads(ls_path.read_text(encoding="utf-8"))
        assert "my_profile" in state["profile"]["info_cache"]
        assert "my_profile" in state["profile"]["profiles_order"]

        # Step 2: Idempotent re-run reports exists
        outcomes2 = ensure_profiles(
            names=["my_profile"],
            user_data_dir=user_data,
            dry_run=False,
            assume_not_running=True,
        )
        assert len(outcomes2) == 1
        assert outcomes2[0]["status"] == "exists"

    def test_batch_provisioning_and_unique_backup(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()

        # Initial profile creation
        ensure_profiles(
            names=["profile_a"],
            user_data_dir=user_data,
            dry_run=False,
            assume_not_running=True,
        )

        # Batch creation of 2 more profiles
        outcomes = ensure_profiles(
            names=["profile_b", "profile_c"],
            user_data_dir=user_data,
            dry_run=False,
            assume_not_running=True,
        )
        assert len(outcomes) == 2
        assert all(o["status"] == "created" for o in outcomes)

        # Check backup created
        backups = list(user_data.glob("Local State.baa-backup-*"))
        assert len(backups) >= 1
        for backup in backups:
            mode = stat.S_IMODE(backup.stat().st_mode)
            assert mode == 0o600

        # Verify state integrity
        ls_path = user_data / "Local State"
        state = json.loads(ls_path.read_text(encoding="utf-8"))
        info = state["profile"]["info_cache"]
        assert "profile_a" in info
        assert "profile_b" in info
        assert "profile_c" in info
        assert state["profile"]["metrics"]["next_bucket_index"] == 4

    def test_match_by_display_name(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        ls_path = user_data / "Local State"
        ls_data = {
            "profile": {
                "info_cache": {
                    "Default": {
                        "name": "CustomDisplay",
                    }
                }
            }
        }
        ls_path.write_text(json.dumps(ls_data), encoding="utf-8")

        outcomes = ensure_profiles(
            names=["customdisplay"],
            user_data_dir=user_data,
            dry_run=False,
            assume_not_running=True,
        )
        assert len(outcomes) == 1
        assert outcomes[0]["status"] == "exists"
        assert outcomes[0]["dir_name"] == "Default"

    def test_running_guard_raises_error(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()

        with (
            patch(
                "modules.profile.src.capabilities_profile_importer.brave_is_running",
                return_value=True,
            ),
            pytest.raises(BraveBrowserError, match="Brave appears to be running"),
        ):
            ensure_profiles(
                names=["test_profile"],
                user_data_dir=user_data,
                dry_run=False,
                assume_not_running=False,
            )

    def test_advisory_lock_blocks_concurrent_run(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        lock_file = user_data / ".baa-profile.lock"

        # Hold exclusive flock
        fd = os.open(lock_file, os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with pytest.raises(
                BraveBrowserError, match="Another profile provisioning process"
            ):
                ensure_profiles(
                    names=["conflict_profile"],
                    user_data_dir=user_data,
                    dry_run=False,
                    assume_not_running=True,
                )
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)

    def test_ensure_profiles_from_csv(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        csv_file = tmp_path / "custom.csv"
        csv_file.write_text(
            "no,profile,username,password\n1,csv_user,u@gmail.com,p\n", encoding="utf-8"
        )

        outcomes = ensure_profiles(
            user_data_dir=user_data,
            csv_path=csv_file,
            assume_not_running=True,
        )
        assert len(outcomes) == 1
        assert outcomes[0]["name"] == "csv_user"
        assert outcomes[0]["status"] == "created"

    def test_discover_profiles(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        ls_path = user_data / "Local State"
        ls_data = {
            "profile": {
                "info_cache": {
                    "Profile 1": {"name": "Work"},
                    "Profile 2": {"name": "Personal"},
                }
            }
        }
        ls_path.write_text(json.dumps(ls_data), encoding="utf-8")

        profiles = discover_profiles(user_data)
        assert len(profiles) == 2
        assert "Profile 1" in profiles
        assert "Profile 2" in profiles

    def test_discover_profiles_malformed(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        ls_path = user_data / "Local State"
        # Non-dict profile block
        ls_path.write_text(json.dumps({"profile": "not_a_dict"}), encoding="utf-8")
        assert discover_profiles(user_data) == {}


class TestGuardLogic:
    """Test guard liveness functions."""

    def test_socket_live_nonexistent(self, tmp_path: Path) -> None:
        sock_path = tmp_path / "nonexistent.sock"
        assert _socket_live(sock_path) is False

    def test_brave_is_running_closed_dir(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        assert brave_is_running(user_data) is False


class TestProfileAlphabeticalSorting:
    """Test that profile import and export are sorted alphabetically by profile (A-Z)."""

    def test_ensure_profiles_sorts_alphabetically(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()

        outcomes = ensure_profiles(
            names=["zebra", "apple", "monkey"],
            user_data_dir=user_data,
            dry_run=True,
            assume_not_running=True,
        )
        assert [o["name"] for o in outcomes] == ["apple", "monkey", "zebra"]

    def test_export_profiles_sorts_alphabetically(self, tmp_path: Path) -> None:
        import csv

        from modules.profile.src.capabilities_profile_exporter import ProfileExporter

        user_data = tmp_path / "user_data"
        user_data.mkdir()

        ls_path = user_data / "Local State"
        ls_data = {
            "profile": {
                "info_cache": {
                    "Profile 1": {"name": "ZebraProfile"},
                    "Profile 2": {"name": "AppleProfile"},
                    "Profile 3": {"name": "MonkeyProfile"},
                }
            }
        }
        (user_data / "Profile 1").mkdir()
        (user_data / "Profile 2").mkdir()
        (user_data / "Profile 3").mkdir()
        ls_path.write_text(json.dumps(ls_data), encoding="utf-8")

        target_csv = tmp_path / "exported_profile.csv"
        exporter = ProfileExporter()
        res = exporter.export_profiles(output_path=target_csv, user_data_dir=user_data)
        assert res["status"] == "success"

        with open(target_csv, newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))

        header = rows[0]
        data_rows = rows[1:]

        assert header == ["no", "profile", "username", "password"]
        assert [r[1] for r in data_rows] == [
            "AppleProfile",
            "MonkeyProfile",
            "ZebraProfile",
        ]
        assert [r[0] for r in data_rows] == ["1", "2", "3"]


class TestSortingUtilities:
    """Test dedicated sorting utility functions for profile and password records."""

    def test_sort_profile_names(self) -> None:
        names = ["Zebra", "apple", "Banana", "carrot"]
        assert sort_profile_names(names) == ["apple", "Banana", "carrot", "Zebra"]

    def test_sort_profile_records(self) -> None:
        records = [
            {"profile": "Zebra", "username": "z"},
            {"profile": "apple", "username": "a"},
            {"profile": "Banana", "username": "b"},
        ]
        sorted_records = sort_profile_records(records)
        assert [r["profile"] for r in sorted_records] == ["apple", "Banana", "Zebra"]

    def test_sort_password_rows(self) -> None:
        rows = [
            ["user_z", "pass_z", "https://z.com", ""],
            ["user_a", "pass_a", "https://a.com", ""],
            ["user_b", "pass_b", "https://a.com", ""],
        ]
        sorted_rows = sort_password_rows(rows)
        assert sorted_rows[0] == ["user_a", "pass_a", "https://a.com", ""]
        assert sorted_rows[1] == ["user_b", "pass_b", "https://a.com", ""]
        assert sorted_rows[2] == ["user_z", "pass_z", "https://z.com", ""]

    def test_sort_credentials_by_site(self) -> None:
        creds: dict[str, ProfileCreds] = {
            "p1": {"username": "z_user", "password": "p", "url": "https://z.com"},
            "p2": {"username": "a_user", "password": "p", "url": "https://a.com"},
            "p3": {"username": "m_user", "password": "p", "url": "https://m.com"},
        }
        sorted_creds = sort_credentials_by_site(creds)
        assert list(sorted_creds.keys()) == ["p2", "p3", "p1"]


class TestProfileExporterPreservesCredentials:
    """Regression: a malformed profile.csv must not wipe existing credentials.

    Covers the reported bug where adding a new account and running login/export
    overwrote profile.csv back to blank username/password for all 10 accounts,
    because a strict CSV parse failure (e.g. a duplicate name) silently reset
    existing_creds to {}.
    """

    def test_export_preserves_credentials_when_csv_has_duplicate_name(
        self, tmp_path: Path
    ) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        ls_path = user_data / "Local State"
        ls_data = {
            "profile": {
                "info_cache": {
                    "arwaky001": {"name": "arwaky001"},
                }
            }
        }
        (user_data / "arwaky001").mkdir()
        ls_path.write_text(json.dumps(ls_data), encoding="utf-8")

        # CSV has a duplicate profile name → strict parse raises ConfigurationError.
        bad_csv = tmp_path / "profile.csv"
        bad_csv.write_text(
            "no,profile,username,password\n"
            "1,arwaky001,arwaky001@gmail.com,RakaArwaky1005\n"
            "2,arwaky001,arwaky001@gmail.com,RakaArwaky1005\n",
            encoding="utf-8",
        )

        exporter = ProfileExporter()
        res = exporter.export_profiles(output_path=bad_csv, user_data_dir=user_data)
        assert res["status"] == "success"

        content = bad_csv.read_text(encoding="utf-8")
        # arwaky001 (valid row) must keep its username/password — not wiped to blank.
        assert "arwaky001,arwaky001@gmail.com,RakaArwaky1005" in content

    def test_export_preserves_csv_only_account_when_strict_parse_fails(
        self, tmp_path: Path
    ) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        ls_path = user_data / "Local State"
        ls_path.write_text(
            json.dumps({"profile": {"info_cache": {}}}), encoding="utf-8"
        )

        # zbrandNEW is in profile.csv but NOT registered in Brave yet.
        bad_csv = tmp_path / "profile.csv"
        bad_csv.write_text(
            "no,profile,username,password\n"
            "1,zbrandNEW,zbrand@gmail.com,Secret123\n"
            "2,zbrandNEW,zbrand@gmail.com,Secret123\n",  # duplicate → strict fail
            encoding="utf-8",
        )

        exporter = ProfileExporter()
        res = exporter.export_profiles(output_path=bad_csv, user_data_dir=user_data)
        assert res["status"] == "success"

        content = bad_csv.read_text(encoding="utf-8")
        # csv-only account must be preserved with its credentials.
        assert "zbrandNEW,zbrand@gmail.com,Secret123" in content
