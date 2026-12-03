"""
Unit tests for XDG compliance, fsutil permissions, and WorkspaceProvisioner.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from modules.shared import (
    APP_NAME,
    DEFAULT_CACHE,
    DEFAULT_CONFIG,
    DEFAULT_LOG,
    DEFAULT_OUTPUT,
    DEFAULT_SESSION,
    DEFAULT_VENV,
    XDG_DATA_HOME,
    copy_private_file,
    ensure_private_dir,
    ensure_private_file,
    resolve_base_dir,
    write_private_text,
)


class TestXDGConstants:
    """Test XDG path resolution constants and functions."""

    def test_app_name(self) -> None:
        assert APP_NAME == "baa"

    def test_default_venv_path(self) -> None:
        assert DEFAULT_VENV == XDG_DATA_HOME / "venv"

    def test_resolve_base_dir_absolute(self) -> None:
        custom_dir = "/tmp/my_custom_xdg"
        res = resolve_base_dir(
            "XDG_DATA_HOME", {"XDG_DATA_HOME": custom_dir}, vendor=True
        )
        assert res == Path(custom_dir) / APP_NAME

        res_no_vendor = resolve_base_dir(
            "XDG_DATA_HOME", {"XDG_DATA_HOME": custom_dir}, vendor=False
        )
        assert res_no_vendor == Path(custom_dir)

    def test_resolve_base_dir_empty_uses_default(self) -> None:
        res = resolve_base_dir("XDG_DATA_HOME", {"XDG_DATA_HOME": ""}, vendor=True)
        assert res.name == APP_NAME

    def test_resolve_base_dir_relative_warns_and_falls_back(self) -> None:
        with pytest.warns(RuntimeWarning, match="is not an absolute path"):
            res = resolve_base_dir(
                "XDG_DATA_HOME", {"XDG_DATA_HOME": "relative/path"}, vendor=True
            )
        assert res.name == APP_NAME


class TestFSUtilPermissions:
    """Test filesystem permissions enforcement (0700 dir, 0600 file)."""

    def test_ensure_private_dir(self, tmp_path: Path) -> None:
        target = tmp_path / "subdir" / "priv_dir"
        ensure_private_dir(target)
        assert target.exists()
        assert target.is_dir()
        mode = target.stat().st_mode & 0o777
        assert mode == 0o700

    def test_ensure_private_file(self, tmp_path: Path) -> None:
        test_file = tmp_path / "loose_file.txt"
        test_file.write_text("secret")
        os.chmod(test_file, 0o644)

        ensure_private_file(test_file)
        mode = test_file.stat().st_mode & 0o777
        assert mode == 0o600

    def test_write_private_text(self, tmp_path: Path) -> None:
        test_file = tmp_path / "secret.txt"
        write_private_text(test_file, "supersecret")
        assert test_file.read_text(encoding="utf-8") == "supersecret"
        mode = test_file.stat().st_mode & 0o777
        assert mode == 0o600

    def test_copy_private_file(self, tmp_path: Path) -> None:
        src = tmp_path / "source.txt"
        src.write_text("data")
        os.chmod(src, 0o644)

        dst = tmp_path / "destination.txt"
        copy_private_file(src, dst)
        assert dst.read_text(encoding="utf-8") == "data"
        mode = dst.stat().st_mode & 0o777
        assert mode == 0o600


class TestWorkspaceProvisioner:
    """Test WorkspaceProvisioner behavior."""

    def test_init_workspace_creates_symlinks_and_gitignore(
        self, tmp_path: Path
    ) -> None:
        from modules.workspace.src.root_workspace_container import WorkspaceContainer

        provisioner = WorkspaceContainer().provisioner
        provisioner.init_workspace(tmp_path)

        dot_baa = tmp_path / ".baa"
        assert dot_baa.exists()
        assert dot_baa.is_dir()

        # Check symlinks
        log_link = dot_baa / "log"
        output_link = dot_baa / "output"
        session_link = dot_baa / "session"
        config_link = dot_baa / "config"
        cache_link = dot_baa / "cache"
        venv_link = dot_baa / "venv"

        for link, target in [
            (log_link, DEFAULT_LOG),
            (output_link, DEFAULT_OUTPUT),
            (session_link, DEFAULT_SESSION),
            (config_link, DEFAULT_CONFIG),
            (cache_link, DEFAULT_CACHE),
            (venv_link, DEFAULT_VENV),
        ]:
            assert link.is_symlink() or link.exists()
            if link.is_symlink():
                assert link.resolve() == target.resolve()

        # Check .venv symlink in workspace root
        cwd_venv = tmp_path / ".venv"
        assert cwd_venv.is_symlink()
        assert cwd_venv.resolve() == DEFAULT_VENV.resolve()

        # Check .gitignore
        gitignore = tmp_path / ".gitignore"
        assert gitignore.exists()
        content = gitignore.read_text(encoding="utf-8")
        assert ".baa/" in content
        assert ".venv" in content

    def test_init_workspace_is_idempotent(self, tmp_path: Path) -> None:
        from modules.workspace.src.root_workspace_container import WorkspaceContainer

        provisioner = WorkspaceContainer().provisioner
        res1 = provisioner.init_workspace(tmp_path)
        res2 = provisioner.init_workspace(tmp_path)

        assert res1["dot_baa"] == res2["dot_baa"]
        dot_baa = tmp_path / ".baa"
        assert (dot_baa / "log").exists() or (dot_baa / "log").is_symlink()
        assert (tmp_path / ".venv").is_symlink()

    def test_init_workspace_replaces_stale_regular_dir(self, tmp_path: Path) -> None:
        dot_baa = tmp_path / ".baa"
        stale_log = dot_baa / "log"
        stale_log.mkdir(parents=True, exist_ok=True)
        (stale_log / "dummy.txt").write_text("dummy", encoding="utf-8")

        from modules.workspace.src.root_workspace_container import WorkspaceContainer

        provisioner = WorkspaceContainer().provisioner
        provisioner.init_workspace(tmp_path)

        assert stale_log.is_symlink()
        assert stale_log.resolve() == DEFAULT_LOG.resolve()

    def test_init_workspace_replaces_stale_cwd_venv(self, tmp_path: Path) -> None:
        """A stale non-venv directory in the .venv slot is stashed and linked."""
        stale_venv = tmp_path / ".venv"
        stale_venv.mkdir(parents=True, exist_ok=True)
        (stale_venv / "dummy.txt").write_text("dummy", encoding="utf-8")

        from modules.workspace.src.root_workspace_container import WorkspaceContainer

        provisioner = WorkspaceContainer().provisioner
        provisioner.init_workspace(tmp_path)

        assert stale_venv.is_symlink()
        assert stale_venv.resolve() == DEFAULT_VENV.resolve()
        # Verify stale directory was moved aside and not destroyed
        stale_dirs = list(tmp_path.glob(".venv.stale-*"))
        assert len(stale_dirs) == 1
        assert (stale_dirs[0] / "dummy.txt").read_text(encoding="utf-8") == "dummy"

    def test_init_workspace_adopts_real_venv_directory(self, tmp_path: Path) -> None:
        """An existing virtualenv in the .venv slot survives `baa init`."""
        real_venv = tmp_path / ".venv"
        (real_venv / "bin").mkdir(parents=True)
        (real_venv / "bin" / "python").write_text("#!/bin/sh\n", encoding="utf-8")
        (real_venv / "pyvenv.cfg").write_text("home = /usr/bin\n", encoding="utf-8")

        from modules.workspace.src.root_workspace_container import WorkspaceContainer

        provisioner = WorkspaceContainer().provisioner
        provisioner.init_workspace(tmp_path)

        # The interpreter is still on disk at the same path.
        assert (real_venv / "bin" / "python").exists()
        assert (real_venv / "pyvenv.cfg").exists()
        # No stashing happened: a working venv is adopted, never moved aside.
        assert list(tmp_path.glob(".venv.stale-*")) == []

    def test_init_workspace_links_empty_venv_slot(self, tmp_path: Path) -> None:
        """An empty (non-virtualenv) .venv slot falls back to the DEFAULT_VENV link."""
        (tmp_path / ".venv").mkdir(parents=True)

        from modules.workspace.src.root_workspace_container import WorkspaceContainer

        provisioner = WorkspaceContainer().provisioner
        provisioner.init_workspace(tmp_path)

        assert (tmp_path / ".venv").is_symlink()
        assert (tmp_path / ".venv").resolve() == DEFAULT_VENV.resolve()
        # The empty directory was stashed aside, not destroyed.
        assert len(list(tmp_path.glob(".venv.stale-*"))) == 1

    def test_init_workspace_is_idempotent_with_real_venv(self, tmp_path: Path) -> None:
        """Repeated init keeps a real venv intact."""
        real_venv = tmp_path / ".venv"
        (real_venv / "bin").mkdir(parents=True)
        (real_venv / "bin" / "python").write_text("#!/bin/sh\n", encoding="utf-8")
        (real_venv / "pyvenv.cfg").write_text("home = /usr/bin\n", encoding="utf-8")

        from modules.workspace.src.root_workspace_container import WorkspaceContainer

        provisioner = WorkspaceContainer().provisioner
        provisioner.init_workspace(tmp_path)
        provisioner.init_workspace(tmp_path)

        assert (real_venv / "bin" / "python").exists()
        assert list(tmp_path.glob(".venv.stale-*")) == []
