"""
Integration test: the Google DI container wires capabilities into the
aggregate orchestrator end to end.
"""

from __future__ import annotations

from modules.google.src.root_google_container import GoogleContainer
from modules.shared.src.google.contract_google_aggregate import IGoogleAggregate
from modules.shared.src.google.contract_google_protocol import (
    IGoogleLoginProtocol,
    IGoogleLogoutProtocol,
    IGoogleSessionProtocol,
)


class TestGoogleContainerWiring:
    """Validate dependency-injection wiring of the Google feature."""

    def test_container_exposes_aggregate(self) -> None:
        container = GoogleContainer(browser_aggregate=None)
        aggregate = container.get_aggregate()
        assert isinstance(aggregate, IGoogleAggregate)
        assert aggregate is container.orchestrator

    def test_container_injects_all_capabilities(self) -> None:
        container = GoogleContainer(browser_aggregate=None)
        assert isinstance(container.login_automation, IGoogleLoginProtocol)
        assert isinstance(container.logout_automation, IGoogleLogoutProtocol)
        assert isinstance(container.session_storage, IGoogleSessionProtocol)
