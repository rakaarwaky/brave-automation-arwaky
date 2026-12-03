"""CLI Feature DI Container.

Wires feature aggregates to CliCommandSurface.
"""

from __future__ import annotations

from modules.browser.src.contract_browser_exec_aggregate import (
    IBrowserExecOrchestrator,
)
from modules.cli.src.surface_cli_command import CliCommandSurface
from modules.feature_9router.src.contract_9router_aggregate import (
    INineRouterAggregate,
)
from modules.google.src.contract_google_aggregate import IGoogleAggregate
from modules.password.src.contract_password_aggregate import IPasswordAggregate
from modules.profile.src.contract_profile_aggregate import IProfileAggregate
from modules.workspace.src.contract_workspace_aggregate import (
    IWorkspaceAggregate,
)


class CliContainer:
    """DI container wiring CLI surface."""

    def __init__(
        self,
        profile_aggregate: IProfileAggregate,
        password_aggregate: IPasswordAggregate,
        workspace_aggregate: IWorkspaceAggregate,
        google_aggregate: IGoogleAggregate,
        ninerouter_aggregate: INineRouterAggregate,
        browser_aggregate: IBrowserExecOrchestrator,
    ) -> None:
        self.surface: CliCommandSurface = CliCommandSurface(
            profile_aggregate=profile_aggregate,
            password_aggregate=password_aggregate,
            workspace_aggregate=workspace_aggregate,
            google_aggregate=google_aggregate,
            ninerouter_aggregate=ninerouter_aggregate,
            browser_aggregate=browser_aggregate,
        )

    def get_surface(self) -> CliCommandSurface:
        """Return initialized CLI command surface."""
        return self.surface
