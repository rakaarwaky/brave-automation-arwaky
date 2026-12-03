"""
Unit tests for profile reconcile and rename capabilities.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from modules.profile.src.capabilities_profile_reconciler import ProfileReconciler
from modules.profile.src.capabilities_profile_renamer import ProfileRenamer
from modules.shared.src.utility_profile_discovery import (
    read_local_state,
)


def _write_ls(user_data_dir: Path, info_cache: dict) -> None:
    ls_path = user_data_dir / "Local State"
    ls_data = {"profile": {"info_cache": info_cache}}
    ls_path.write_text(json.dumps(ls_data), encoding="utf-8")


def _make_dir(user_data_dir: Path, name: str) -> None:
    (user_data_dir / name).mkdir(parents=True, exist_ok=True)
    (user_data_dir / name / "Preferences").write_text(
        json.dumps({"profile": {"name": name}}), encoding="utf-8"
    )


class TestProfileReconcilerDetectOnly:
    """Detect-only reconcile against profile.csv."""

    def test_clean_when_all_profiles_match(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        _write_ls(
            user_data, {"Default": {"name": "Default"}, "alice": {"name": "alice"}}
        )
        _make_dir(user_data, "Default")
        _make_dir(user_data, "alice")
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text(
            "no,profile,username,password\n1,alice,u@g.com,p\n", encoding="utf-8"
        )

        res = ProfileReconciler().reconcile_profiles(
            csv_path=csv_file, user_data_dir=user_data, dry_run=True
        )
        assert res["status"] == "clean"
        assert res["total_drift"] == 0
        assert res["unknown"] == []
        assert res["missing"] == []
        assert res["mismatched"] == []

    def test_reports_unknown_missing_mismatched(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        _write_ls(
            user_data,
            {
                "Default": {"name": "Default"},
                "rogue": {"name": "rogue"},
                "prof1": {"name": "alice"},
            },
        )
        _make_dir(user_data, "Default")
        _make_dir(user_data, "rogue")
        _make_dir(user_data, "prof1")
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text(
            "no,profile,username,password\n1,alice,u@g.com,p\n2,mallory,u@g.com,p\n",
            encoding="utf-8",
        )

        res = ProfileReconciler().reconcile_profiles(
            csv_path=csv_file, user_data_dir=user_data, dry_run=True
        )
        assert res["status"] == "drift"
        assert res["total_drift"] == 3
        assert {u["dir_name"] for u in res["unknown"]} == {"rogue"}
        assert {m["name"] for m in res["missing"]} == {"mallory"}
        mm = {mm["dir_name"]: mm["csv_name"] for mm in res["mismatched"]}
        assert mm == {"prof1": "alice"}

    def test_default_never_unknown(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        _write_ls(user_data, {"Default": {"name": "Default"}})
        _make_dir(user_data, "Default")
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text(
            "no,profile,username,password\n1,alice,u@g.com,p\n", encoding="utf-8"
        )

        res = ProfileReconciler().reconcile_profiles(
            csv_path=csv_file, user_data_dir=user_data, dry_run=True
        )
        assert res["status"] == "drift"
        assert not any(u["dir_name"].lower() == "default" for u in res["unknown"])

    def test_missing_csv_detect_only_is_empty_not_error(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        _write_ls(user_data, {"Default": {"name": "Default"}})
        _make_dir(user_data, "Default")

        res = ProfileReconciler().reconcile_profiles(
            csv_path=tmp_path / "nope.csv", user_data_dir=user_data, dry_run=True
        )
        assert res["status"] == "clean"
        assert res["total_drift"] == 0  # Default excluded from unknown

    def test_missing_csv_prune_raises(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        _write_ls(user_data, {"Default": {"name": "Default"}})

        with pytest.raises(Exception, match="Profile CSV file not found"):
            ProfileReconciler().reconcile_profiles(
                csv_path=tmp_path / "nope.csv", user_data_dir=user_data, prune=True
            )


class TestProfileReconcilerPrune:
    def test_prune_removes_unknown_dir_and_registry(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        _write_ls(
            user_data,
            {"Default": {"name": "Default"}, "rogue": {"name": "rogue"}},
        )
        _make_dir(user_data, "Default")
        _make_dir(user_data, "rogue")
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text("no,profile,username,password\n", encoding="utf-8")

        ProfileReconciler().reconcile_profiles(
            csv_path=csv_file,
            user_data_dir=user_data,
            prune=True,
            assume_not_running=True,
        )
        assert not (user_data / "rogue").exists()
        ls = read_local_state(user_data)
        assert "rogue" not in ls["profile"]["info_cache"]
        assert "rogue" not in ls["profile"]["profiles_order"]

    def test_prune_never_touches_default(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        _write_ls(
            user_data, {"Default": {"name": "Default"}, "rogue": {"name": "rogue"}}
        )
        _make_dir(user_data, "Default")
        _make_dir(user_data, "rogue")
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text("no,profile,username,password\n", encoding="utf-8")

        ProfileReconciler().reconcile_profiles(
            csv_path=csv_file,
            user_data_dir=user_data,
            prune=True,
            assume_not_running=True,
        )
        assert (user_data / "Default").exists()
        ls = read_local_state(user_data)
        assert "Default" in ls["profile"]["info_cache"]

    def test_prune_protects_dir_with_user_data(self, tmp_path: Path) -> None:
        """A dir that still holds Cookies/Login Data/History must not be rmtree'd.

        It is moved to .baa-pruned-backups/ instead, and the registry entry is
        removed so the profile no longer shows as 'unknown' in future runs.
        """
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        _write_ls(
            user_data, {"Default": {"name": "Default"}, "rogue": {"name": "rogue"}}
        )
        _make_dir(user_data, "Default")
        # rogue dir holds user data
        _make_dir(user_data, "rogue")
        (user_data / "rogue" / "Cookies").write_text("x", encoding="utf-8")
        (user_data / "rogue" / "History").write_text("x", encoding="utf-8")
        (user_data / "rogue" / "Login Data").write_text("x", encoding="utf-8")
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text("no,profile,username,password\n", encoding="utf-8")

        ProfileReconciler().reconcile_profiles(
            csv_path=csv_file,
            user_data_dir=user_data,
            prune=True,
            assume_not_running=True,
        )
        # The original dir is no longer at user_data/rogue
        assert not (user_data / "rogue").exists()
        # But the user data is preserved under .baa-pruned-backups
        backup = user_data / ".baa-pruned-backups" / "rogue"
        assert backup.is_dir(), "rogue dir must be moved to backup, not deleted"
        assert (backup / "Cookies").is_file()
        assert (backup / "History").is_file()
        assert (backup / "Login Data").is_file()
        # Registry entry removed
        ls = read_local_state(user_data)
        assert "rogue" not in ls["profile"]["info_cache"]

    def test_prune_rejects_running_browser(self, tmp_path: Path, monkeypatch) -> None:
        """Prune must refuse to run if brave_is_running returns True, even with
        assume_not_running=True (assume_not_running only bypasses the rename/ensure
        guard, not the destructive prune guard)."""
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        _write_ls(
            user_data, {"Default": {"name": "Default"}, "rogue": {"name": "rogue"}}
        )
        _make_dir(user_data, "Default")
        _make_dir(user_data, "rogue")
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text("no,profile,username,password\n", encoding="utf-8")

        import importlib as _il

        # safe_prune_unknown resolves the guard module via importlib at call time
        # using the digit-path ``modules.9router.src.utility_profile_guard`` (not
        # the ``feature_9router`` alias), so patch the module it actually reads.
        guard = _il.import_module("modules.9router.src.utility_profile_guard")
        monkeypatch.setattr(guard, "brave_is_running", lambda *a, **k: True)

        from modules.shared.src.taxonomy_common_error import BraveBrowserError

        with pytest.raises(BraveBrowserError, match="running browser"):
            ProfileReconciler().reconcile_profiles(
                csv_path=csv_file,
                user_data_dir=user_data,
                prune=True,
                assume_not_running=True,
            )
        # rogue dir must be untouched
        assert (user_data / "rogue").is_dir()
        ls = read_local_state(user_data)
        assert "rogue" in ls["profile"]["info_cache"]


class TestProfileReconcilerAutoFix:
    def test_auto_fix_creates_missing_and_renames(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        _write_ls(
            user_data, {"Default": {"name": "Default"}, "prof1": {"name": "alice"}}
        )
        _make_dir(user_data, "Default")
        _make_dir(user_data, "prof1")
        csv_file = tmp_path / "profile.csv"
        csv_file.write_text(
            "no,profile,username,password\n1,bob,u@g.com,p\n2,alice,u@g.com,p\n",
            encoding="utf-8",
        )

        res = ProfileReconciler().reconcile_profiles(
            csv_path=csv_file,
            user_data_dir=user_data,
            auto_fix=True,
            assume_not_running=True,
        )
        assert res["status"] == "clean"
        assert res["total_drift"] == 0
        assert (user_data / "alice").is_dir()
        assert (user_data / "bob").is_dir()
        assert not (user_data / "prof1").exists()
        ls = read_local_state(user_data)
        assert "alice" in ls["profile"]["info_cache"]
        assert ls["profile"]["info_cache"]["alice"]["name"] == "alice"
        assert ls["profile"]["profiles_order"] == ["Default", "alice", "bob"]


class TestProfileRenamer:
    def test_rename_folder_and_registry(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        _write_ls(user_data, {"prof1": {"name": "prof1"}})
        _make_dir(user_data, "prof1")

        res = ProfileRenamer().rename_profile(
            old_name="prof1",
            new_name="alice",
            user_data_dir=user_data,
            assume_not_running=True,
        )
        assert res["old"] == "prof1"
        assert res["new"] == "alice"
        assert (user_data / "alice").is_dir()
        assert not (user_data / "prof1").exists()
        ls = read_local_state(user_data)
        assert ls["profile"]["info_cache"]["alice"]["name"] == "alice"
        assert "prof1" not in ls["profile"]["info_cache"]
        prefs = json.loads(
            (user_data / "alice" / "Preferences").read_text(encoding="utf-8")
        )
        assert prefs["profile"]["name"] == "alice"

    def test_rename_default_rejected(self, tmp_path: Path) -> None:
        # Renaming TO 'Default' is reserved (target), but renaming FROM 'Default'
        # is allowed so profiles mapped to the Default folder can be fixed.
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        _write_ls(user_data, {"prof1": {"name": "prof1"}})
        _make_dir(user_data, "prof1")

        with pytest.raises(Exception, match="reserved"):
            ProfileRenamer().rename_profile(
                old_name="prof1",
                new_name="Default",
                user_data_dir=user_data,
                assume_not_running=True,
            )

    def test_rename_conflict_rejected(self, tmp_path: Path) -> None:
        user_data = tmp_path / "user_data"
        user_data.mkdir()
        _write_ls(user_data, {"prof1": {"name": "prof1"}, "alice": {"name": "alice"}})
        _make_dir(user_data, "prof1")
        _make_dir(user_data, "alice")

        with pytest.raises(Exception, match="already exists"):
            ProfileRenamer().rename_profile(
                old_name="prof1",
                new_name="alice",
                user_data_dir=user_data,
                assume_not_running=True,
            )
