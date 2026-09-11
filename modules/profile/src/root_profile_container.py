"""Profile Feature DI Container.

Wires Profile capabilities to ProfileOrchestrator agent.
"""
from __future__ import annotations

from modules.profile.src.agent_profile_orchestrator import ProfileOrchestrator
from modules.profile.src.capabilities_profile_discovery import ProfileDiscoverer
from modules.profile.src.capabilities_profile_guard import ProfileGuard
from modules.profile.src.capabilities_profile_manager import ProfileManager
from modules.shared.src.contract_profile_aggregate import IProfileAggregate
from modules.shared.src.contract_profile_protocol import (
    IProfileDiscoveryProtocol,
    IProfileGuardProtocol,
    IProfileManagerProtocol,
)


class ProfileContainer:
    """DI container wiring profile capabilities and agent orchestrator."""

    def __init__(self) -> None:
        self.discovery: IProfileDiscoveryProtocol = ProfileDiscoverer()
        self.guard: IProfileGuardProtocol = ProfileGuard()
        self.manager: IProfileManagerProtocol = ProfileManager()
        self.orchestrator: IProfileAggregate = ProfileOrchestrator(
            discovery=self.discovery,
            guard=self.guard,
            manager=self.manager,
        )

    def get_aggregate(self) -> IProfileAggregate:
        """Return initialized profile aggregate."""
        return self.orchestrator
