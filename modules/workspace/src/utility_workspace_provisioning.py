"""Shared workspace utility: path resolution and stale-directory stashing."""

from __future__ import annotations

import secrets
import time
from pathlib import Path

from modules.shared.src.taxonomy_common_vo import ProfileDirectory


def resolve_workspace_path(target_dir: Path | str | ProfileDirectory) -> Path:
    """Resolve a profile directory VO, Path, or str to a concrete absolute Path."""
    if isinstance(target_dir, ProfileDirectory):
        return Path(target_dir.value).resolve()
    return Path(target_dir).resolve()


def stash_stale_directory(link_path: Path) -> Path:
    """
    Rename a stale regular directory out of the link slot (never delete it).

    A stale directory inside .baa/ is preserved by moving it to
    <name>.stale-<timestamp>-<nonce> next to the link so the user can recover
    their data.
    """
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for _ in range(10):
        suffix = secrets.token_hex(3)
        candidate = link_path.with_name(f"{link_path.name}.stale-{stamp}-{suffix}")
        if not candidate.exists():
            break
    else:
        candidate = link_path.with_name(
            f"{link_path.name}.stale-{stamp}-{time.time_ns()}"
        )
    link_path.rename(candidate)
    return candidate
