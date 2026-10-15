"""Google Feature DI Container.

Wires Google capabilities to GoogleOrchestrator agent.
"""

from __future__ import annotations

from modules.google.src.agent_google_orchestrator import GoogleOrchestrator
from modules.google.src.capabilities_google_login import GoogleLoginAutomation
from modules.google.src.capabilities_google_logout import GoogleLogoutAutomation
from modules.google.src.capabilities_google_session import GoogleSessionStorage
from modules.shared.src.browser.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.google.contract_google_aggregate import IGoogleAggregate
from modules.shared.src.google.contract_google_protocol import (
    IGoogleLoginProtocol,
    IGoogleLogoutProtocol,
    IGoogleSessionProtocol,
)


class GoogleContainer:
    """DI container wiring Google capabilities and agent orchestrator."""

    def __init__(self, browser_aggregate: IBrowserAggregate | None = None) -> None:
        if browser_aggregate is None:
            from modules.browser.src.root_browser_container import BrowserContainer

            browser_aggregate = BrowserContainer().get_orchestrator()
        self.login_automation: IGoogleLoginProtocol = GoogleLoginAutomation()
        self.logout_automation: IGoogleLogoutProtocol = GoogleLogoutAutomation()
        self.session_storage: IGoogleSessionProtocol = GoogleSessionStorage()
        self.orchestrator: IGoogleAggregate = GoogleOrchestrator(
            login_automation=self.login_automation,
            logout_automation=self.logout_automation,
            session_storage=self.session_storage,
            browser_aggregate=browser_aggregate,
        )

    def get_aggregate(self) -> IGoogleAggregate:
        """Return initialized Google aggregate."""
        return self.orchestrator
