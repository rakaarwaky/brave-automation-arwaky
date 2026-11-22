"""Application composition root entry point for Brave Automation (baa).

Bootstraps all feature containers, wires dependency injection, and starts the system.
"""

from __future__ import annotations

import sys

from modules.browser.src.root_browser_container import BrowserContainer
from modules.cli.src.root_cli_container import CliContainer
from modules.cli.src.surface_cli_command import CliCommandSurface, set_active_surface
from modules.google.src.root_google_container import GoogleContainer
from modules.omniroute.src.root_omniroute_container import OmniRouteContainer
from modules.password.src.root_password_container import PasswordContainer
from modules.profile.src.root_profile_container import ProfileContainer
from modules.workspace.src.root_workspace_container import WorkspaceContainer


class ApplicationContainer:
    """Master composition root container for the application."""

    def __init__(self) -> None:
        self.workspace = WorkspaceContainer()
        self.browser = BrowserContainer()
        self.profile = ProfileContainer()
        self.password = PasswordContainer()
        self.google = GoogleContainer(browser_aggregate=self.browser.get_orchestrator())
        self.omni = OmniRouteContainer(browser_agg=self.browser.get_orchestrator())
        self.cli = CliContainer(
            profile_aggregate=self.profile.get_aggregate(),
            password_aggregate=self.password.get_aggregate(),
            workspace_aggregate=self.workspace.get_aggregate(),
            google_aggregate=self.google.get_aggregate(),
            omni_aggregate=self.omni.get_aggregate(),
            browser_exec_aggregate=self.browser.get_browser_exec(),
        )


def create_cli_surface() -> CliCommandSurface:
    """Factory creating and wiring the CLI surface."""
    app = ApplicationContainer()
    surface = app.cli.get_surface()
    set_active_surface(surface)
    return surface


def main(argv: list[str] | None = None) -> None:
    """Application CLI entry point."""
    surface = create_cli_surface()
    from modules.cli.src.surface_cli_command import main as surface_main

    surface_main(argv, surface=surface)


if __name__ == "__main__":
    main(sys.argv[1:])
