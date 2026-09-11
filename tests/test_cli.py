"""
Unit tests for CLI commands router and execution.
"""
from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import patch

import pytest

from modules.cli import main


class TestCLICommands:
    """Test CLI commands invocation."""

    def test_cli_help(self) -> None:
        with patch("sys.argv", ["bwc", "--help"]):
            with pytest.raises(SystemExit) as exc:
                main()
            assert exc.value.code == 0

    def test_cli_no_args(self) -> None:
        with patch("sys.argv", ["bwc"]):
            # Prints help and returns cleanly
            main()

    def test_cli_init(self, tmp_path: Path) -> None:
        target = tmp_path / "test_workspace"
        with patch("sys.argv", ["bwc", "init", "--dir", str(target)]):
            main()

        assert (target / ".bwc").is_dir()
        assert (target / ".gitignore").is_file()

    def test_cli_profile_list(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        with patch.dict(os.environ, {"BWC_BRAVE_USER_DATA_DIR": str(user_data)}):
            with patch("sys.argv", ["bwc", "profile", "list"]):
                main()

    def test_cli_profile_ensure_dry_run(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text("no,profile,username,password\n1,testuser,user@gmail.com,pass123\n")
        with patch.dict(
            os.environ,
            {"BWC_BRAVE_USER_DATA_DIR": str(user_data)},
        ), patch("sys.argv", ["bwc", "profile", "ensure", "--csv", str(csv_file), "--dry-run"]):
            main()

    def test_cli_password_list(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text("no,profile,username,password\n1,alice,alice@gmail.com,secretpass\n")
        with patch("sys.argv", ["bwc", "password", "list", "--csv", str(csv_file)]):
            main()

    def test_cli_password_generate(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text("no,profile,username,password\n1,bob,bob@gmail.com,bobpass\n")
        all_dir = tmp_path / "all_csv"
        prof_dir = tmp_path / "prof_csv"
        with patch(
            "sys.argv",
            [
                "bwc",
                "password",
                "generate",
                "--csv",
                str(csv_file),
                "--all-dir",
                str(all_dir),
                "--profile-dir",
                str(prof_dir),
            ],
        ):
            main()

        assert (all_dir / "all_passwords.csv").is_file()
        assert (prof_dir / "bob.csv").is_file()

    def test_cli_list_flag(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        with patch.dict(os.environ, {"BWC_BRAVE_USER_DATA_DIR": str(user_data)}):
            with patch("sys.argv", ["bwc", "--list"]):
                main()

    def test_cli_google_login(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text("no,profile,username,password\n1,prof1,u1@gmail.com,p1\n")
        with patch("modules.google.login_all_profiles_from_csv", return_value=[{"profile": "prof1", "status": "success", "message": "OK"}]):
            with patch("sys.argv", ["bwc", "google", "login", "--csv", str(csv_file), "--profile", "prof1"]):
                main()

    def test_cli_google_logout(self) -> None:
        with patch("modules.google.logout_profile", return_value={"profile": "prof1", "status": "success", "message": "OK"}):
            with patch("sys.argv", ["bwc", "google", "logout", "--profile", "prof1"]):
                main()

    def test_cli_google_session_list(self) -> None:
        fake_sessions = [
            {"profile": "p1", "cookie_count": 5, "path": "/fake/p1_cookies.json"}
        ]
        with patch("modules.google.list_saved_sessions", return_value=fake_sessions):
            with patch("sys.argv", ["bwc", "google", "session", "list"]):
                main()

    def test_cli_google_session_clear(self) -> None:
        with patch("modules.google.clear_session_cookies", return_value=True):
            with patch("sys.argv", ["bwc", "google", "session", "clear", "--profile", "p1"]):
                main()

    def test_cli_profile_list_browser(self, tmp_path: Path) -> None:
        user_data = tmp_path / "chrome_user_data"
        user_data.mkdir()
        with patch("modules.cli.src.main.browser_user_data_dir", return_value=user_data):
            with patch("sys.argv", ["bwc", "profile", "list", "--browser", "chrome"]):
                main()

    def test_cli_password_import(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "passwords.csv"
        csv_file.write_text("name,url,username,password,note\nGoogle,https://accounts.google.com,u@gmail.com,p,\n")
        with patch("sys.argv", ["bwc", "password", "import", "--csv", str(csv_file)]):
            main()

    def test_cli_profile_list_with_csv(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text("no,profile,username,password\n1,p1,u1@gmail.com,secret1\n")
        with patch.dict(os.environ, {"BWC_BRAVE_USER_DATA_DIR": str(user_data)}):
            with patch("sys.argv", ["bwc", "profile", "list", "--csv", str(csv_file)]):
                main()

    def test_cli_profile_ensure_with_csv(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text("no,profile,username,password\n1,p1,u1@gmail.com,secret1\n")
        with patch.dict(os.environ, {"BWC_BRAVE_USER_DATA_DIR": str(user_data)}):
            with patch("sys.argv", ["bwc", "profile", "ensure", "--csv", str(csv_file), "--dry-run"]):
                main()

    def test_cli_password_generate_with_csv(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text("no,profile,username,password\n1,p1,u1@gmail.com,secret1\n")
        all_dir = tmp_path / "all_csv"
        prof_dir = tmp_path / "prof_csv"
        with patch(
            "sys.argv",
            [
                "bwc",
                "password",
                "generate",
                "--csv",
                str(csv_file),
                "--all-dir",
                str(all_dir),
                "--profile-dir",
                str(prof_dir),
            ],
        ):
            main()

        assert (all_dir / "all_passwords.csv").is_file()
        assert (prof_dir / "p1.csv").is_file()


