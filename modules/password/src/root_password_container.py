"""Password Feature DI Container.

Wires Password capabilities to PasswordOrchestrator agent.
"""
from __future__ import annotations

from modules.password.src.agent_password_orchestrator import PasswordOrchestrator
from modules.password.src.capabilities_password_exporter import PasswordExporter
from modules.password.src.capabilities_password_importer import PasswordImporter
from modules.shared.src.contract_password_aggregate import IPasswordAggregate
from modules.shared.src.contract_password_protocol import (
    IPasswordExporterProtocol,
    IPasswordImporterProtocol,
)


class PasswordContainer:
    """DI container wiring password capabilities and agent orchestrator."""

    def __init__(self) -> None:
        self.exporter: IPasswordExporterProtocol = PasswordExporter()
        self.importer: IPasswordImporterProtocol = PasswordImporter()
        self.orchestrator: IPasswordAggregate = PasswordOrchestrator(
            exporter=self.exporter,
            importer=self.importer,
        )

    def get_aggregate(self) -> IPasswordAggregate:
        """Return initialized password aggregate."""
        return self.orchestrator
