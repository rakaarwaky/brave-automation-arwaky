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
        with patch("sys.argv", ["baa", "--help"]):
            with pytest.raises(SystemExit) as exc:
                main()
            assert exc.value.code == 0

    def test_cli_version(self) -> None:
        with patch("sys.argv", ["baa", "--version"]):
            with pytest.raises(SystemExit) as exc:
                main()
            assert exc.value.code == 0

    def test_cli_no_args(self) -> None:
        with patch("sys.argv", ["baa"]):
            # Prints help and returns cleanly
            main()

    def test_cli_init(self, tmp_path: Path) -> None:
        target = tmp_path / "test_workspace"
        with patch("sys.argv", ["baa", "init", "--dir", str(target)]):
            main()

        assert (target / ".baa").is_dir()
        assert (target / ".gitignore").is_file()

    def test_cli_profile_list(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        with (
            patch.dict(os.environ, {"BAA_BRAVE_USER_DATA_DIR": str(user_data)}),
            patch("sys.argv", ["baa", "profile", "list"]),
        ):
            main()

    def test_cli_profile_ensure_dry_run(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text(
            "no,profile,username,password\n1,testuser,user@gmail.com,pass123\n"
        )
        with (
            patch.dict(
                os.environ,
                {"BAA_BRAVE_USER_DATA_DIR": str(user_data)},
            ),
            patch(
                "sys.argv",
                ["baa", "profile", "ensure", "--csv", str(csv_file), "--dry-run"],
            ),
        ):
            main()

    def test_cli_password_list(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text(
            "no,profile,username,password\n1,alice,alice@gmail.com,secretpass\n"
        )
        with patch("sys.argv", ["baa", "password", "list", "--csv", str(csv_file)]):
            main()

    def test_cli_password_generate(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text(
            "no,profile,username,password\n1,bob,bob@gmail.com,bobpass\n"
        )
        all_dir = tmp_path / "all_csv"
        with patch(
            "sys.argv",
            [
                "baa",
                "password",
                "generate",
                "--csv",
                str(csv_file),
                "--all-dir",
                str(all_dir),
            ],
        ):
            main()

        assert (all_dir / "passwords.csv").is_file()

    def test_cli_list_flag(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        with (
            patch.dict(os.environ, {"BAA_BRAVE_USER_DATA_DIR": str(user_data)}),
            patch("sys.argv", ["baa", "--list"]),
        ):
            main()

    def test_cli_google_login(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text("no,profile,username,password\n1,prof1,u1@gmail.com,p1\n")
        from modules.google.src.agent_google_orchestrator import GoogleOrchestrator
        from modules.shared.src.taxonomy_common_vo import GoogleResponse

        canned = GoogleResponse(
            op="login",
            ok=True,
            payload=[{"profile": "prof1", "status": "success", "message": "OK"}],
        )
        with (
            patch.object(GoogleOrchestrator, "execute", return_value=canned),
            patch(
                "sys.argv",
                [
                    "baa",
                    "google",
                    "login",
                    "--csv",
                    str(csv_file),
                    "--profile",
                    "prof1",
                ],
            ),
        ):
            main()

    def test_cli_google_logout(self) -> None:
        with (
            patch(
                "modules.google.logout_profile",
                return_value={"profile": "prof1", "status": "success", "message": "OK"},
            ),
            patch("sys.argv", ["baa", "google", "logout", "--profile", "prof1"]),
        ):
            main()

    def test_cli_google_session_list(self) -> None:
        fake_sessions = [
            {"profile": "p1", "cookie_count": 5, "path": "/fake/p1_cookies.json"}
        ]
        with (
            patch("modules.google.list_saved_sessions", return_value=fake_sessions),
            patch("sys.argv", ["baa", "google", "session", "list"]),
        ):
            main()

    def test_cli_profile_sync_redacts_sync_code(self) -> None:
        """The 24-word Sync Chain code must never appear in full in logs."""
        from modules.profile.src.agent_profile_orchestrator import (
            ProfileOrchestrator,
        )
        from modules.shared.src.taxonomy_common_vo import ProfileResponse

        secret_code = (
            "logic loyal you monitor govern industry join switch dignity "
            "liberty check bring dance alone faint coconut photo clip humble "
            "clap twice walnut concert transfer soft"
        )
        canned = ProfileResponse(
            op="sync_profiles",
            ok=True,
            payload={
                "source_profile": "arwaky90",
                "sync_code": secret_code,
                "total_targets": 2,
                "joined_count": 2,
                "outcomes": [
                    {"profile": "p1", "status": "joined", "error": None},
                    {"profile": "p2", "status": "joined", "error": None},
                ],
            },
        )
        with (
            patch.object(ProfileOrchestrator, "execute", return_value=canned),
            patch(
                "sys.argv",
                ["baa", "profile", "sync", "--source", "arwaky90", "--code", "x y z"],
            ),
            patch("modules.cli.src.surface_cli_command.logger") as mock_logger,
        ):
            main()

        # Inspect every logger call for the full secret; it must never appear.
        all_calls = mock_logger.info.call_args_list
        leaked = False
        for call in all_calls:
            rendered = " ".join(str(a) for a in call.args)
            rendered += " ".join(f"{k}={v}" for k, v in call.kwargs.items())
            if secret_code in rendered:
                leaked = True
                break
        assert not leaked, "Full Sync Chain code leaked into logs"
        # The redacted prefix form should be present instead.
        assert any("sync_code_words" in (c.kwargs) for c in all_calls), (
            "Expected redacted sync_code_words field in log"
        )

    def test_cli_google_session_clear(self) -> None:
        with (
            patch("modules.google.clear_session_cookies", return_value=True),
            patch("sys.argv", ["baa", "google", "session", "clear", "--profile", "p1"]),
        ):
            main()

    def test_cli_profile_list_browser(self, tmp_path: Path) -> None:
        user_data = tmp_path / "chrome_user_data"
        user_data.mkdir()
        with (
            patch("modules.cli.src.main.browser_user_data_dir", return_value=user_data),
            patch("sys.argv", ["baa", "profile", "list", "--browser", "chrome"]),
        ):
            main()

    def test_cli_password_import(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "passwords.csv"
        csv_file.write_text(
            "username,password,sites,note\nu@gmail.com,p,https://accounts.google.com,\n"
        )
        with patch("sys.argv", ["baa", "password", "import", "--csv", str(csv_file)]):
            main()

    def test_cli_profile_list_with_csv(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text("no,profile,username,password\n1,p1,u1@gmail.com,secret1\n")
        with (
            patch.dict(os.environ, {"BAA_BRAVE_USER_DATA_DIR": str(user_data)}),
            patch("sys.argv", ["baa", "profile", "list", "--csv", str(csv_file)]),
        ):
            main()

    def test_cli_profile_ensure_with_csv(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text("no,profile,username,password\n1,p1,u1@gmail.com,secret1\n")
        with (
            patch.dict(os.environ, {"BAA_BRAVE_USER_DATA_DIR": str(user_data)}),
            patch(
                "sys.argv",
                ["baa", "profile", "ensure", "--csv", str(csv_file), "--dry-run"],
            ),
        ):
            main()

    def test_cli_password_generate_with_csv(self, tmp_path: Path) -> None:
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text("no,profile,username,password\n1,p1,u1@gmail.com,secret1\n")
        all_dir = tmp_path / "all_csv"
        with patch(
            "sys.argv",
            [
                "baa",
                "password",
                "generate",
                "--csv",
                str(csv_file),
                "--all-dir",
                str(all_dir),
            ],
        ):
            main()

        assert (all_dir / "passwords.csv").is_file()

    def test_cli_interactive_exit(self) -> None:
        with (
            patch("sys.argv", ["baa", "interactive"]),
            patch("builtins.input", side_effect=["0"]),
        ):
            main()

    def test_cli_interactive_flag(self) -> None:
        with (
            patch("sys.argv", ["baa", "-i"]),
            patch("builtins.input", side_effect=["q"]),
        ):
            main()

    def test_cli_interactive_help_and_exit(self) -> None:
        with (
            patch("sys.argv", ["baa", "interactive"]),
            patch("builtins.input", side_effect=["6", "", "0"]),
        ):
            main()

    def test_cli_interactive_quick_list(self) -> None:
        with (
            patch("sys.argv", ["baa", "interactive"]),
            patch("builtins.input", side_effect=["5", "", "0"]),
        ):
            main()

    def test_cli_interactive_eof_handling(self) -> None:
        with (
            patch("sys.argv", ["baa", "interactive"]),
            patch("builtins.input", side_effect=EOFError),
        ):
            main()

    def test_cli_no_args_isatty(self) -> None:
        with (
            patch("sys.argv", ["baa"]),
            patch("sys.stdin.isatty", return_value=True),
            patch("builtins.input", side_effect=["0"]),
        ):
            main()

    def test_cli_interactive_profile_menu(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        with (
            patch.dict(os.environ, {"BAA_BRAVE_USER_DATA_DIR": str(user_data)}),
            patch("sys.argv", ["baa", "interactive"]),
            patch("builtins.input", side_effect=["1", "1", "", "", "", "0", "0"]),
        ):
            main()

    def test_build_cli_parser(self) -> None:
        from modules.cli.src.surface_cli_router import build_cli_parser

        parser = build_cli_parser("1.0.0")
        assert parser.prog == "baa"
        args = parser.parse_args(["--list"])
        assert args.list is True
        args_init = parser.parse_args(["init", "--dir", "/tmp"])
        assert args_init.target_dir == "/tmp"
