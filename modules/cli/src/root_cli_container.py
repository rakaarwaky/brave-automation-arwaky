"""CLI Feature DI Container.

Wires feature aggregates to CliCommandSurface.
"""

from __future__ import annotations

from modules.cli.src.surface_cli_command import CliCommandSurface
from modules.shared.src.browser.contract_browser_exec_aggregate import (
    IBrowserExecOrchestrator,
)
from modules.shared.src.google.contract_google_aggregate import IGoogleAggregate
from modules.shared.src.ninerouter.contract_9router_aggregate import (
    INineRouterAggregate,
)
from modules.shared.src.omniroute.contract_omniroute_aggregate import (
    IOmniRouteAggregate,
)
from modules.shared.src.password.contract_password_aggregate import IPasswordAggregate
from modules.shared.src.profile.contract_profile_aggregate import IProfileAggregate
from modules.shared.src.workspace.contract_workspace_aggregate import (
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
        omni_aggregate: IOmniRouteAggregate,
        ninerouter_aggregate: INineRouterAggregate,
        browser_aggregate: IBrowserExecOrchestrator,
    ) -> None:
        self.surface: CliCommandSurface = CliCommandSurface(
            profile_aggregate=profile_aggregate,
            password_aggregate=password_aggregate,
            workspace_aggregate=workspace_aggregate,
            google_aggregate=google_aggregate,
            omni_aggregate=omni_aggregate,
            ninerouter_aggregate=ninerouter_aggregate,
            browser_aggregate=browser_aggregate,
        )

    def get_surface(self) -> CliCommandSurface:
        """Return initialized CLI command surface."""
        return self.surface
