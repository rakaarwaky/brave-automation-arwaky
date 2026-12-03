"""
Acceptance tests for FR-003: Interactive Menu Mode (modules/cli/FRD.md).
Validates end-to-end interactive terminal menu navigation, default prompt fallbacks,
and graceful exit workflows.
"""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import patch

import pytest

from modules.cli import main


class TestAcceptanceFrdCli003:
    """Acceptance test suite for FR-003 (Interactive Menu Mode)."""

    def test_interactive_mode_workflow_profiles_and_exit(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """
        Acceptance Criteria:
        1. User invokes `baa interactive`.
        2. Terminal displays main interactive menu.
        3. User selects '1' (Profile Management) -> '1' (List Profiles) -> accepts defaults.
        4. User returns to main menu with '0'.
        5. User exits with '0'.
        6. Entire session completes cleanly without traceback or abnormal termination.
        """
        user_data = tmp_path / "brave_user_data"
        user_data.mkdir()
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text(
            "no,profile,username,password\n1,work,work@gmail.com,secret\n"
        )

        env_patch = {
            "BAA_BRAVE_USER_DATA_DIR": str(user_data),
        }

        # Sequence of inputs:
        # Main menu: "1" (Profile Management)
        # Submenu: "1" (List Profiles)
        # Prompt csv: str(csv_file)
        # Prompt browser: "brave"
        # Pause: ""
        # Submenu: "0" (Back to Main)
        # Main menu: "0" (Exit)
        inputs = ["1", "1", str(csv_file), "brave", "", "0", "0"]

        with (
            patch.dict(os.environ, env_patch),
            patch("sys.argv", ["baa", "interactive"]),
            patch("sys.stdin.isatty", return_value=True),
            patch("builtins.input", side_effect=inputs),
        ):
            main()

        captured = capsys.readouterr()
        assert "Interactive Mode" in captured.out
        assert "Thank you for using baa!" in captured.out

    def test_interactive_mode_workspace_init_flow(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """
        Acceptance Criteria:
        1. User selects option '4' (Workspace Initialization).
        2. User specifies a target directory.
        3. Workspace files and symlinks are created.
        4. Returns to main menu and exits.
        """
        target_ws = tmp_path / "interactive_ws"
        inputs = ["4", str(target_ws), "", "0"]

        with (
            patch("sys.argv", ["baa", "-i"]),
            patch("sys.stdin.isatty", return_value=True),
            patch("builtins.input", side_effect=inputs),
        ):
            main()

        assert target_ws.is_dir()
        assert (target_ws / ".baa").is_dir()
        assert (target_ws / ".gitignore").is_file()

        captured = capsys.readouterr()
        assert "Thank you for using baa!" in captured.out

    def test_interactive_mode_ctrl_c_graceful_exit(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """
        Acceptance Criteria:
        1. User starts interactive wizard.
        2. User hits Ctrl+C (KeyboardInterrupt) at prompt.
        3. CLI catches _MenuExit and exits cleanly without unhandled Python traceback.
        """
        with (
            patch("sys.argv", ["baa", "interactive"]),
            patch("sys.stdin.isatty", return_value=True),
            patch("builtins.input", side_effect=KeyboardInterrupt),
        ):
            main()

        captured = capsys.readouterr()
        assert "Exiting interactive mode." in captured.out
