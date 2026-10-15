"""
Workspace provisioner for Brave Automation (baa) on Linux.

Implements workspace initialization with XDG directories, local workspace
symlinks (.baa/ pointing to XDG paths), sample environment setup, and
.gitignore management.


XDG spec compliance notes:
  * All application directories are created 0700 (spec mandates 0700 for
    auto-created directories; plain mkdir would inherit a 0775 umask).
  * Secret-bearing files (profile.csv) are created 0600, never the umask default.
  * A stale regular directory inside .baa/ is NEVER deleted silently: it is
    renamed to <name>.stale-<timestamp> next to the link so data recovery
    stays possible.
  * .baa/config is a symlink into $XDG_CONFIG_HOME/baa. When archiving or
    syncing the workspace, avoid dereferencing symlinks (plain ``tar`` and
    ``rsync`` do the right thing; ``rsync -L`` / ``tar -h`` would copy the
    user's real credentials into the archive).
"""

import secrets
import time
from pathlib import Path
from typing import Any

from modules.shared.src.taxonomy_common_constant import (
    DEFAULT_CACHE,
    DEFAULT_CONFIG,
    DEFAULT_LOG,
    DEFAULT_OUTPUT,
    DEFAULT_SESSION,
    DEFAULT_VENV,
    WORKSPACE_PROFILE_CSV_TEMPLATE,
    XDG_CACHE_HOME,
    XDG_CONFIG_HOME,
    XDG_DATA_HOME,
    XDG_STATE_HOME,
)
from modules.shared.src.taxonomy_common_vo import ProfileDirectory
from modules.shared.src.utility_common_fs import (
    ensure_private_dir,
    ensure_private_file,
    write_private_text,
)
from modules.shared.src.utility_common_logger import logger
from modules.shared.src.utility_common_path import resolve_base_dir
from modules.shared.src.workspace.contract_workspace_protocol import (
    IWorkspaceProvisionerProtocol,
)


# ─── Block 1: Class Definition & Constructor ──────────────
class WorkspaceProvisioner(IWorkspaceProvisionerProtocol):
    """Workspace directory provisioning with XDG symlinks and .gitignore management."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
    def initialize_workspace(
        self,
        target_dir: Path | str | ProfileDirectory = ".",
    ) -> dict[str, Any]:
        """Bootstrap workspace directory, symlinks, profile.csv, and .gitignore."""
        path_arg = (
            target_dir.value if isinstance(target_dir, ProfileDirectory) else target_dir
        )
        return self.init_workspace(path_arg)

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def init_workspace(self, target_dir: Path | str = ".") -> dict[str, Any]:
        """
        Initialize workspace in 4 sequential steps:

        Step 1: Ensure standard XDG directories exist as private (0700).
        Step 2: Provision .baa directory with symlinks to XDG paths.
        Step 3: Provision workspace profile.csv template if missing (created 0600).
        Step 4: Update .gitignore with .baa/ and CSV entries.

        Args:
            target_dir: Workspace directory to provision.

        Returns:
            Dictionary containing paths and provisioning results.
        """
        target_path = Path(str(target_dir)).resolve()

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
                    moved = self._stash_stale_directory(link_path)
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
                    moved = self._stash_stale_directory(dot_venv)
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

        # Step 3: Provision profile.csv template if missing (private 0600)
        profile_csv_dest = target_path / "profile.csv"
        profile_csv_created = not profile_csv_dest.exists()
        if profile_csv_created:
            write_private_text(profile_csv_dest, WORKSPACE_PROFILE_CSV_TEMPLATE)
        ensure_private_file(profile_csv_dest)

        # Step 4: Add ignored entries to .gitignore
        git_ignore = target_path / ".gitignore"
        entries = [
            ".baa/",
            ".baa",
            ".env",
            ".venv",
            ".venv/",
            "profile.csv",
            "passwords.csv",
            "all_passwords.csv",
            "password_manager/",
            "profile_passwords/",
        ]
        gitignore_updated = False
        if git_ignore.exists():
            content = git_ignore.read_text(encoding="utf-8")
            existing_lines = {line.strip() for line in content.splitlines()}
            to_add = [e for e in entries if e not in existing_lines]
            if to_add:
                if content and not content.endswith("\n"):
                    content += "\n"
                for entry in to_add:
                    content += f"{entry}\n"
                git_ignore.write_text(content, encoding="utf-8")
                gitignore_updated = True
        else:
            git_ignore.write_text("\n".join(entries) + "\n", encoding="utf-8")
            gitignore_updated = True

        return {
            "target_dir": str(target_path),
            "dot_baa": str(dot_baa),
            "xdg": {
                "data": str(XDG_DATA_HOME),
                "state": str(XDG_STATE_HOME),
                "config": str(XDG_CONFIG_HOME),
                "cache": str(XDG_CACHE_HOME),
                "venv": str(DEFAULT_VENV),
            },
            "symlinks": created_links,
            "profile_csv_created": profile_csv_created,
            "gitignore_updated": gitignore_updated,
        }

    @staticmethod
    def _stash_stale_directory(link_path: Path) -> Path:
        """
        Rename a stale regular directory out of the link slot (never delete it).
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

    def __repr__(self) -> str:
        return "WorkspaceProvisioner()"
