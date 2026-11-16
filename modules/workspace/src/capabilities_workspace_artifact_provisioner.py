"""
Workspace artifact provisioner capability.

Provisions workspace artifacts: profile.csv template and .gitignore entries.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from modules.shared.src.common.taxonomy_common_constant import (
    WORKSPACE_PROFILE_CSV_TEMPLATE,
)
from modules.shared.src.common.taxonomy_common_vo import ProfileDirectory
from modules.shared.src.common.utility_common_fs import (
    ensure_private_file,
    write_private_text,
)
from modules.shared.src.common.utility_workspace_provisioning import (
    resolve_workspace_path,
)
from modules.shared.src.workspace.contract_workspace_protocol import (
    IWorkspaceArtifactProvisionerProtocol,
)


# ─── Block 1: Module Declaration ─────────────────────────────
class WorkspaceArtifactProvisioner(IWorkspaceArtifactProvisionerProtocol):
    """Provisions workspace artifacts: profile.csv template and .gitignore entries."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Module Contract ─────────────────────────────
    def provision_artifacts(
        self,
        target_dir: Path | str | ProfileDirectory,
    ) -> dict[str, Any]:
        """Write profile.csv template (0600) if missing and update .gitignore."""
        target_path = resolve_workspace_path(target_dir)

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
            "profile_csv_created": profile_csv_created,
            "gitignore_updated": gitignore_updated,
        }

    # ─── Block 3: Module Helpers ─────────────────────────────
    def __repr__(self) -> str:
        return "WorkspaceArtifactProvisioner()"
