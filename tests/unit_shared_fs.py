"""
Unit tests for shared filesystem utilities (utility_common_fs.py).
Tests permission hardening, atomic replacement, and path canonicalization.
"""

from __future__ import annotations

import stat
from pathlib import Path

import pytest

from modules.shared.src.utility_common_fs import (
    copy_private_file,
    ensure_private_dir,
    ensure_private_file,
    write_private_text,
)
from modules.shared.src.utility_common_path import resolve_base_dir


class TestUnitSharedFs:
    """Unit tests for utility_common_fs."""

    def test_resolve_base_dir_default(self) -> None:
        path = resolve_base_dir("XDG_DATA_HOME", environ={}, vendor=True)
        assert path.is_absolute()
        assert path.name == "baa"

    def test_resolve_base_dir_no_vendor(self) -> None:
        path = resolve_base_dir("XDG_DATA_HOME", environ={}, vendor=False)
        assert path.is_absolute()
        assert path.name != "baa"

    def test_resolve_base_dir_relative_warns_and_falls_back(self) -> None:
        with pytest.warns(RuntimeWarning, match="relative"):
            resolved = resolve_base_dir(
                "XDG_DATA_HOME", environ={"XDG_DATA_HOME": "relative/path"}
            )
        assert resolved.is_absolute()
        assert "relative/path" not in str(resolved)

    def test_ensure_private_dir(self, tmp_path: Path) -> None:
        target = tmp_path / "private_dir"
        res = ensure_private_dir(target)
        assert res == target
        assert target.is_dir()
        mode = stat.S_IMODE(target.stat().st_mode)
        assert mode == 0o700

    def test_ensure_private_dir_idempotent(self, tmp_path: Path) -> None:
        target = tmp_path / "idempotent_dir"
        ensure_private_dir(target)
        # Call second time
        res = ensure_private_dir(target)
        assert res == target
        assert stat.S_IMODE(target.stat().st_mode) == 0o700

    def test_ensure_private_file(self, tmp_path: Path) -> None:
        target = tmp_path / "private_file.txt"
        target.write_text("sample", encoding="utf-8")
        target.chmod(0o644)
        ensure_private_file(target)
        assert stat.S_IMODE(target.stat().st_mode) == 0o600

    def test_write_private_text(self, tmp_path: Path) -> None:
        target = tmp_path / "atomic.txt"
        written = write_private_text(target, "hello private world\n")
        assert written == target
        assert target.read_text(encoding="utf-8") == "hello private world\n"
        assert stat.S_IMODE(target.stat().st_mode) == 0o600

    def test_write_private_text_overwrites_cleanly(self, tmp_path: Path) -> None:
        target = tmp_path / "overwrite.txt"
        write_private_text(target, "first version")
        write_private_text(target, "second version")
        assert target.read_text(encoding="utf-8") == "second version"
        assert stat.S_IMODE(target.stat().st_mode) == 0o600

    def test_copy_private_file(self, tmp_path: Path) -> None:
        src = tmp_path / "source.txt"
        src.write_text("chunked copy payload", encoding="utf-8")
        dst = tmp_path / "destination.txt"
        copied = copy_private_file(src, dst)
        assert copied == dst
        assert dst.read_text(encoding="utf-8") == "chunked copy payload"
        assert stat.S_IMODE(dst.stat().st_mode) == 0o600
