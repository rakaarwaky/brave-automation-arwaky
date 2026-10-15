"""
Workspace symlink provisioner capability.

Provisions XDG base directories and .baa symlinks for a workspace target.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from modules.shared.src.taxonomy_common_constant import (
    DEFAULT_CACHE,
    DEFAULT_CONFIG,
    DEFAULT_LOG,
    DEFAULT_OUTPUT,
    DEFAULT_SESSION,
    DEFAULT_VENV,
)
from modules.shared.src.taxonomy_common_vo import ProfileDirectory
from modules.shared.src.utility_common_fs import ensure_private_dir
from modules.shared.src.utility_common_logger import logger
from modules.shared.src.utility_common_path import resolve_base_dir
from modules.shared.src.utility_workspace_provisioning import (
    resolve_workspace_path,
    stash_stale_directory,
)
from modules.shared.src.workspace.contract_workspace_protocol import (
    IWorkspaceSymlinkProvisionerProtocol,
)


# ─── Block 1: Class Definition & Constructor ──────────────
class WorkspaceSymlinkProvisioner(IWorkspaceSymlinkProvisionerProtocol):
    """Provisions XDG base directories and .baa symlinks for a workspace target."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
    def provision_symlinks(
        self,
        target_dir: Path | str | ProfileDirectory,
    ) -> dict[str, Any]:
        """Create XDG dirs, .baa directory with symlinks, and a .venv link."""
        target_path = resolve_workspace_path(target_dir)

        # Step 1: Ensure XDG base directories exist with spec permissions
        resolve_base_dir("XDG_DATA_HOME")
        for directory in (
            DEFAULT_OUTPUT,
            DEFAULT_LOG,
            DEFAULT_SESSION,
            DEFAULT_CONFIG,
            DEFAULT_CACHE,
            DEFAULT_VENV,
        ):
            ensure_private_dir(directory)

        # Step 2: Create .baa directory with symlinks to XDG paths
        dot_baa = target_path / ".baa"
        ensure_private_dir(dot_baa)

        links: dict[str, Path] = {
            "log": DEFAULT_LOG,
            "output": DEFAULT_OUTPUT,
            "session": DEFAULT_SESSION,
            "config": DEFAULT_CONFIG,
            "cache": DEFAULT_CACHE,
            "venv": DEFAULT_VENV,
        }

        created_links: dict[str, str] = {}
        for link_name, xdg_target in links.items():
            ensure_private_dir(xdg_target)
            link_path = dot_baa / link_name

            if link_path.is_symlink() or link_path.exists():
                if link_path.is_dir() and not link_path.is_symlink():
                    moved = stash_stale_directory(link_path)
                    logger.warning(
                        "Stale workspace directory moved aside before linking",
                        path=str(link_path),
                        moved_to=str(moved),
                    )
                else:
                    link_path.unlink(missing_ok=True)

            if not link_path.exists() and not link_path.is_symlink():
                link_path.symlink_to(xdg_target)
                created_links[link_name] = str(xdg_target)

        # Step 2b: Symlink .venv in target_path to DEFAULT_VENV
        dot_venv = target_path / ".venv"
        if dot_venv.resolve() != DEFAULT_VENV.resolve():
            if dot_venv.is_symlink() or dot_venv.exists():
                if dot_venv.is_dir() and not dot_venv.is_symlink():
                    moved = stash_stale_directory(dot_venv)
                    logger.warning(
                        "Stale workspace .venv directory moved aside before linking",
                        path=str(dot_venv),
                        moved_to=str(moved),
                    )
                else:
                    dot_venv.unlink(missing_ok=True)

            if not dot_venv.exists() and not dot_venv.is_symlink():
                dot_venv.symlink_to(DEFAULT_VENV)
                created_links[".venv"] = str(DEFAULT_VENV)

        return {
            "target_dir": str(target_path),
            "dot_baa": str(dot_baa),
            "symlinks": created_links,
        }

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def __repr__(self) -> str:
        return "WorkspaceSymlinkProvisioner()"
