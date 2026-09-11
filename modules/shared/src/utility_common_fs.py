"""
Filesystem helpers enforcing the permission rules of the XDG specification.

The spec is explicit: *"If, when attempting to write a file, the destination
directory is non-existent an attempt should be made to create it with
permission 0700."* Plain ``Path.mkdir(parents=True)`` inherits the process
umask (0775/0755 on most desktops), which exposes state, logs, and sessions
to every local user. These helpers create directories as 0700 and tighten
secret-bearing files to 0600 regardless of umask.
"""
from __future__ import annotations

import contextlib
import logging
import os
import shutil
import tempfile
from pathlib import Path

_log = logging.getLogger(__name__)

from modules.shared.src.utility_common_path import resolve_base_dir

_DIR_MODE = 0o700
_FILE_MODE = 0o600
_CHUNK_SIZE = 64 * 1024
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)


def ensure_private_dir(path: Path) -> Path:
    """
    Create ``path`` (and missing parents) with mode 0700 and return it.

    Existing directories that are already private are left untouched; a
    directory that exists with looser permissions is tightened to 0700.
    Ancestors that this call CREATES (via parents=True) are tightened too —
    otherwise the vendor base (e.g. ~/.cache/baa) stays group-readable while
    only its children are private. Pre-existing ancestors (e.g. ~/.cache,
    shared with other apps) are never touched.
    Failures are non-fatal, but logged as warnings.

    Args:
        path: Directory to guarantee exists and is owner-only.

    Returns:
        The same ``path`` passed in, for chaining.
    """
    newly_created: list[Path] = []
    probe = path
    while probe.parent != probe and not probe.exists():
        newly_created.append(probe)
        probe = probe.parent

    try:
        path.mkdir(parents=True, exist_ok=True, mode=_DIR_MODE)
    except OSError as exc:
        _log.warning("Could not create private dir %s: %s", path, exc)
        return path

    for target in (path, *newly_created):
        try:
            os.chmod(target, _DIR_MODE)
        except OSError as exc:
            _log.warning("Could not tighten permissions for %s to 0700: %s", target, exc)
    return path


def ensure_private_file(path: Path) -> None:
    """
    Tighten an existing file to mode 0600 (owner read/write only).

    No-op when the file does not exist.
    """
    if not path.is_file():
        return
    try:
        os.chmod(path, _FILE_MODE)
    except OSError as exc:
        _log.warning("Could not tighten permissions for %s to 0600: %s", path, exc)


def write_private_text(path: Path, content: str) -> Path:
    """
    Atomically write ``content`` to ``path`` with mode 0600.

    Uses a temporary file in the target directory (created mode 0600), writes
    content, and performs an atomic replace (os.replace). This avoids torn
    reads/writes and guarantees mode 0600 from inception regardless of umask.
    """
    ensure_private_dir(path.parent)
    fd, tmp_path_str = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    tmp_path = Path(tmp_path_str)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        with contextlib.suppress(OSError):
            os.chmod(tmp_path, _FILE_MODE)
        os.replace(tmp_path, path)
    except BaseException:
        with contextlib.suppress(OSError):
            tmp_path.unlink(missing_ok=True)
        raise

    ensure_private_file(path)
    return path



def copy_private_file(src: Path, dst: Path) -> Path:
    """
    Copy ``src`` to ``dst`` ensuring the destination ends up mode 0600.

    Streams content in chunks to prevent memory exhaustion, uses O_NOFOLLOW
    to prevent symlink traversal attacks, and opens the destination file
    directly with mode 0600.
    """
    if not src.is_file():
        raise FileNotFoundError(f"Source file does not exist: {src}")

    ensure_private_dir(dst.parent)
    src_flags = os.O_RDONLY | _O_NOFOLLOW
    try:
        src_fd = os.open(src, src_flags)
    except OSError as exc:
        raise OSError(f"Refusing to copy through symlink source: {src}") from exc

    try:
        dst_flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | _O_NOFOLLOW
        dst_fd = os.open(dst, dst_flags, _FILE_MODE)
    except OSError:
        os.close(src_fd)
        raise

    try:
        with os.fdopen(src_fd, "rb") as sf, os.fdopen(dst_fd, "wb") as df:
            shutil.copyfileobj(sf, df, length=_CHUNK_SIZE)
    except BaseException:
        raise

    ensure_private_file(dst)
    return dst

