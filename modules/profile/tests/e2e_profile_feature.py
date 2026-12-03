"""
End-to-end tests for the profile reconcile + rename + --strict flow.

Covers PRD requirements:
- baa profile reconcile (detect drift, prune unknown, auto-fix missing/mismatched)
- baa profile rename <old> <new>
- baa profile ensure/google login --strict (fail-fast on drift, remediate-then-proceed)
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from unittest.mock import patch

import pytest

from modules.cli import main


def _write_ls(user_data_dir: Path, info_cache: dict) -> None:
    ls_path = user_data_dir / "Local State"
    ls_path.write_text(
        json.dumps({"profile": {"info_cache": info_cache}}),
        encoding="utf-8",
    )


def _make_dir(user_data_dir: Path, name: str) -> None:
    (user_data_dir / name).mkdir(parents=True, exist_ok=True)
    (user_data_dir / name / "Preferences").write_text(
        json.dumps({"profile": {"name": name}}), encoding="utf-8"
    )


def _run(args: list[str], env_override: dict[str, str] | None = None) -> None:
    env = {"BAA_BRAVE_USER_DATA_DIR": str(Path("/tmp/baa-e2e-unused"))}
    if env_override:
        env.update(env_override)
    with patch.dict(os.environ, env, clear=False), patch("sys.argv", ["baa", *args]):
        main()


class TestProfileReconcileRenameE2E:
    def test_reconcile_prune_autofix_and_rename_flow(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        _write_ls(
            user_data,
            {
                "Default": {"name": "Default"},
                "rogue": {"name": "rogue"},
                "prof1": {"name": "Personal"},
            },
        )
        _make_dir(user_data, "Default")
        _make_dir(user_data, "rogue")
        _make_dir(user_data, "prof1")
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text(
            "no,profile,username,password\n1,alice,u@g.com,p\n2,bob,u@g.com,p\n",
            encoding="utf-8",
        )

        env = {"BAA_BRAVE_USER_DATA_DIR": str(user_data)}

        # Detect-only: report drift, mutate nothing.
        with (
            patch.dict(os.environ, env, clear=False),
            patch("sys.argv", ["baa", "profile", "reconcile", "--csv", str(csv_file)]),
        ):
            main()
        assert (user_data / "rogue").exists()
        assert (user_data / "prof1").exists()

        # Prune removes rogue; auto-fix creates alice/bob and renames prof1->alice.
        with (
            patch.dict(os.environ, env, clear=False),
            patch(
                "sys.argv",
                [
                    "baa",
                    "profile",
                    "reconcile",
                    "--csv",
                    str(csv_file),
                    "--prune",
                    "--auto-fix",
                    "--yes",
                ],
            ),
        ):
            main()

        assert not (user_data / "rogue").exists()
        assert not (user_data / "prof1").exists()
        assert (user_data / "alice").is_dir()
        assert (user_data / "bob").is_dir()

        prefs = json.loads(
            (user_data / "alice" / "Preferences").read_text(encoding="utf-8")
        )
        assert prefs["profile"]["name"] == "alice"

    def test_strict_fail_fast_then_remediate(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        _write_ls(
            user_data, {"Default": {"name": "Default"}, "rogue": {"name": "rogue"}}
        )
        _make_dir(user_data, "Default")
        _make_dir(user_data, "rogue")
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text(
            "no,profile,username,password\n1,alice,u@g.com,p\n", encoding="utf-8"
        )

        env = {"BAA_BRAVE_USER_DATA_DIR": str(user_data)}

        # --strict without remediation flag fails fast (non-zero exit).
        with (
            patch.dict(os.environ, env, clear=False),
            patch(
                "sys.argv",
                [
                    "baa",
                    "profile",
                    "ensure",
                    "--csv",
                    str(csv_file),
                    "--strict",
                    "--yes",
                ],
            ),
            pytest.raises(SystemExit),
        ):
            main()

        # Rogue untouched by the failed run.
        assert (user_data / "rogue").exists()

        # --strict --prune --auto-fix remediates drift then proceeds with ensure.
        with (
            patch.dict(os.environ, env, clear=False),
            patch(
                "sys.argv",
                [
                    "baa",
                    "profile",
                    "ensure",
                    "--csv",
                    str(csv_file),
                    "--strict",
                    "--prune",
                    "--auto-fix",
                    "--yes",
                ],
            ),
        ):
            main()

        assert not (user_data / "rogue").exists()
        assert (user_data / "alice").is_dir()

    def test_rename_profile(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        _write_ls(user_data, {"prof1": {"name": "prof1"}})
        _make_dir(user_data, "prof1")
        env = {"BAA_BRAVE_USER_DATA_DIR": str(user_data)}

        with (
            patch.dict(os.environ, env, clear=False),
            patch(
                "sys.argv",
                ["baa", "profile", "rename", "prof1", "alice", "--yes"],
            ),
        ):
            main()

        assert (user_data / "alice").is_dir()
        assert not (user_data / "prof1").exists()
        prefs = json.loads(
            (user_data / "alice" / "Preferences").read_text(encoding="utf-8")
        )
        assert prefs["profile"]["name"] == "alice"
