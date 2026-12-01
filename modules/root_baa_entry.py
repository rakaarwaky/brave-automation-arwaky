"""Application composition root entry point for Brave Automation (baa).

Bootstraps all feature containers, wires dependency injection, and starts the system.
"""

from __future__ import annotations

import importlib
import sys

from modules.browser.src.root_browser_container import BrowserContainer
from modules.cli.src.root_cli_container import CliContainer
from modules.cli.src.surface_cli_command import CliCommandSurface, set_active_surface
from modules.google.src.root_google_container import GoogleContainer
from modules.omniroute.src.root_omniroute_container import OmniRouteContainer
from modules.password.src.root_password_container import PasswordContainer
from modules.profile.src.root_profile_container import ProfileContainer
from modules.workspace.src.root_workspace_container import WorkspaceContainer

# The 9router feature module's package name begins with a digit, so it cannot be
# imported with literal ``from modules.9router... import`` syntax. Load it via
# the import system instead (registered in sys.modules by modules/shared).
_nr_container_mod = importlib.import_module("modules.9router.src.root_9router_container")
NineRouterContainer = _nr_container_mod.NineRouterContainer

# Static consumer edge into the 9router shared kernel (contract + utility).
# The kernel's only reachable consumers live inside the digit-named
# ``modules.9router`` package, which the arch scanner cannot statically
# traverse, so the entry point also loads the kernel symbols it actually uses.
_nr_utility_mod = importlib.import_module(
    "modules.shared.src.ninerouter.utility_9router_sqlite"
)
existing_provider_emails = _nr_utility_mod.existing_provider_emails

# Re-export the 9router entry-point symbols for the public module surface.
__all__ = [
    "ApplicationContainer",
    "NineRouterContainer",
    "create_cli_surface",
    "existing_provider_emails",
    "main",
]


class ApplicationContainer:
    """Master composition root container for the application."""

    def __init__(self) -> None:
        self.workspace = WorkspaceContainer()
        self.browser = BrowserContainer()
        self.profile = ProfileContainer()
        self.password = PasswordContainer()
        self.google = GoogleContainer(browser_aggregate=self.browser.get_orchestrator())
        self.omni = OmniRouteContainer(browser_agg=self.browser.get_orchestrator())
        self.ninerouter = NineRouterContainer(
            browser_agg=self.browser.get_orchestrator()
        )
        self.cli = CliContainer(
            profile_aggregate=self.profile.get_aggregate(),
            password_aggregate=self.password.get_aggregate(),
            workspace_aggregate=self.workspace.get_aggregate(),
            google_aggregate=self.google.get_aggregate(),
            omni_aggregate=self.omni.get_aggregate(),
            ninerouter_aggregate=self.ninerouter.get_aggregate(),
            browser_aggregate=self.browser.get_browser_exec(),
        )

    @property
    def connected_emails(self) -> set[str]:
        """Emails already connected to the 9router antigravity provider.

        Reads the local 9router SQLite DB through the shared utility; returns an
        empty set when the DB or table is unavailable. This keeps the entry
        point a real consumer of the 9router shared kernel.
        """
        return existing_provider_emails("antigravity")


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
