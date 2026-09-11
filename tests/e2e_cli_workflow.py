"""
E2E tests for CLI workflows (tests/e2e_cli_workflow.py).
Validates end-to-end user workflows executing real CLI subcommands and asserting on generated filesystem artifacts.
"""
from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import patch

import pytest

from modules.cli import main


class TestE2ECliWorkflow:
    """End-to-end tests exercising complete CLI workflows across workspace and passwords."""

    def test_full_workspace_and_password_lifecycle(self, tmp_path: Path) -> None:
        workspace = tmp_path / "my_project"
        profile_csv = workspace / "profile.csv"

        # 1. Initialize workspace
        with patch("sys.argv", ["baa", "init", "--dir", str(workspace)]):
            main()

        assert workspace.is_dir()
        assert (workspace / ".baa").is_dir()
        assert (workspace / ".gitignore").is_file()
        assert profile_csv.is_file()

        # Update profile.csv with test identities
        profile_csv.write_text(
            "no,profile,username,password\n"
            "1,dev_alice,alice@example.com,p@ssw0rd1\n"
            "2,dev_bob,bob@example.com,p@ssw0rd2\n"
        )

        # 2. Generate passwords
        all_dir = workspace / "password_manager"
        profile_dir = workspace / "profile_passwords"

        with patch(
            "sys.argv",
            [
                "baa",
                "password",
                "generate",
                "--csv",
                str(profile_csv),
                "--all-dir",
                str(all_dir),
                "--profile-dir",
                str(profile_dir),
            ],
        ):
            main()

        consolidated = all_dir / "all_passwords.csv"
        alice_csv = profile_dir / "dev_alice.csv"
        bob_csv = profile_dir / "dev_bob.csv"

        assert consolidated.is_file()
        assert alice_csv.is_file()
        assert bob_csv.is_file()

        consolidated_text = consolidated.read_text()
        assert "alice@example.com" in consolidated_text
        assert "bob@example.com" in consolidated_text

        # 3. List credentials via CLI
        with patch("sys.argv", ["baa", "password", "list", "--csv", str(profile_csv)]):
            main()

        # 4. Import & inspect generated passwords CSV
        with patch("sys.argv", ["baa", "password", "import", "--csv", str(consolidated)]):
            main()

    def test_e2e_profile_ensure_dry_run_workflow(self, tmp_path: Path) -> None:
        user_data = tmp_path / "mock_brave_data"
        user_data.mkdir()
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text("no,profile,username,password\n1,charlie,charlie@gmail.com,secret123\n")

        with patch.dict(os.environ, {"BAA_BRAVE_USER_DATA_DIR": str(user_data)}), patch(
            "sys.argv",
            ["baa", "profile", "ensure", "--csv", str(csv_file), "--dry-run", "--yes"],
        ):
            main()
