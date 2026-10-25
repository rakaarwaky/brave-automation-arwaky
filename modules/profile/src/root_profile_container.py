"""Profile Feature DI Container.

Wires Profile capabilities to ProfileOrchestrator agent.
"""

from __future__ import annotations

from modules.profile.src.agent_profile_orchestrator import ProfileOrchestrator
from modules.profile.src.capabilities_profile_exporter import ProfileExporter
from modules.profile.src.capabilities_profile_importer import ProfileImporter
from modules.profile.src.capabilities_profile_lister import ProfileLister
from modules.profile.src.capabilities_profile_reconciler import ProfileReconciler
from modules.profile.src.capabilities_profile_renamer import ProfileRenamer
from modules.profile.src.capabilities_profile_reset import ProfileResetter
from modules.profile.src.capabilities_profile_sync import ProfileSyncAutomation
from modules.shared.src.browser.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.profile.contract_profile_aggregate import IProfileAggregate
from modules.shared.src.profile.contract_profile_protocol import (
    IProfileExporterProtocol,
    IProfileImporterProtocol,
    IProfileListerProtocol,
    IProfileReconcilerProtocol,
    IProfileRenamerProtocol,
    IProfileResetterProtocol,
    IProfileSyncProtocol,
)


class ProfileContainer:
    """DI container wiring profile capabilities and agent orchestrator."""

    def __init__(self, browser_aggregate: IBrowserAggregate | None = None) -> None:
        if browser_aggregate is None:
            from modules.browser.src.root_browser_container import BrowserContainer

            browser_aggregate = BrowserContainer().get_orchestrator()
        self.lister: IProfileListerProtocol = ProfileLister()
        self.importer: IProfileImporterProtocol = ProfileImporter()
        self.exporter: IProfileExporterProtocol = ProfileExporter()
        self.resetter: IProfileResetterProtocol = ProfileResetter()
        self.syncer: IProfileSyncProtocol = ProfileSyncAutomation()
        self.renamer: IProfileRenamerProtocol = ProfileRenamer()
        self.reconciler: IProfileReconcilerProtocol = ProfileReconciler()
        self.orchestrator: IProfileAggregate = ProfileOrchestrator(
            lister=self.lister,
            importer=self.importer,
            exporter=self.exporter,
            resetter=self.resetter,
            syncer=self.syncer,
            renamer=self.renamer,
            reconciler=self.reconciler,
            browser_aggregate=browser_aggregate,
        )

    def get_aggregate(self) -> IProfileAggregate:
        """Return initialized profile aggregate."""
        return self.orchestrator
