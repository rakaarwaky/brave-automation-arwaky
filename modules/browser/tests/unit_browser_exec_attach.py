"""Unit: BrowserExecOrchestrator attach_only / cdp_port flow."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

from modules.browser.src.agent_browser_exec_orchestrator import (
    BrowserExecOrchestrator,
)
from modules.browser.src.capabilities_browser_exec import BrowserExecCapability
from modules.shared.src.common.taxonomy_common_vo import (
    BrowserExecRequest,
    PortNumber,
)

_PROFILE = "attach-only-exec"


def _make_page() -> MagicMock:
    page = MagicMock()
    page.viewport_size = {"width": 1024, "height": 768}
    page.url = "https://example.com/page"
    page.title = AsyncMock(return_value="Example Page")
    page.goto = AsyncMock()
    page.mouse.click = AsyncMock()
    page.keyboard.type = AsyncMock()
    page.evaluate = AsyncMock(return_value="eval-result")
    page.wait_for_load_state = AsyncMock()
    page.screenshot = AsyncMock(return_value=b"\x89PNG")
    page.context = MagicMock()
    page.context.pages = []
    page.context.browser = MagicMock()
    return page


def _make_orchestrator_with_connector() -> BrowserExecOrchestrator:
    """Build an orchestrator with a mocked connector that yields a fake page."""
    cap = BrowserExecCapability()
    connector = MagicMock()
    connector.connect_cdp.return_value = MagicMock()
    orch = BrowserExecOrchestrator(exec_capability=cap, connector=connector)
    return orch


class TestAttachOnlyFlow:
    """Verify attach_only connects CDP and binds the page."""

    def test_attach_only_without_connector_raises(self) -> None:
        """attach_only=True without a connector raises BraveBrowserError."""
        cap = BrowserExecCapability()
        orch = BrowserExecOrchestrator(exec_capability=cap, connector=None)
        request = BrowserExecRequest(
            op="page_info",
            profile=_PROFILE,
            attach_only=True,
            cdp_port=PortNumber(9222),
        )
        response = orch.execute(request)
        assert response.ok is False
        assert "attach_only requires a browser connector" in (response.error or "")

    def test_attach_only_without_resolvable_port_raises(self) -> None:
        """attach_only=True without cdp_port or registry entry raises."""
        orch = _make_orchestrator_with_connector()
        request = BrowserExecRequest(
            op="page_info",
            profile=_PROFILE,
            attach_only=True,
            cdp_port=None,
        )
        response = orch.execute(request)
        assert response.ok is False
        assert "attach_only requires a resolvable CDP port" in (response.error or "")

    def test_attach_only_binds_page_and_executes_op(self) -> None:
        """attach_only connects CDP, binds the page, and executes the op."""
        cap = BrowserExecCapability()
        connector = MagicMock()

        # The connector's connect_cdp returns an async context manager
        # whose __aenter__ returns a fake page.
        fake_page = _make_page()
        conn = MagicMock()
        conn.__aenter__ = AsyncMock(return_value=fake_page)
        conn.__aexit__ = AsyncMock(return_value=None)
        connector.connect_cdp.return_value = conn

        orch = BrowserExecOrchestrator(exec_capability=cap, connector=connector)
        request = BrowserExecRequest(
            op="page_info",
            profile=_PROFILE,
            attach_only=True,
            cdp_port=PortNumber(9222),
        )
        response = orch.execute(request)

        assert response.ok is True
        assert response.op == "page_info"
        connector.connect_cdp.assert_called_once_with(PortNumber(9222))
        # After attach, the capability should have the page bound
        assert cap.has_page(_PROFILE) is True

    def test_attach_only_skips_when_page_already_bound(self) -> None:
        """If a page is already bound, attach_only is a no-op for binding."""
        cap = BrowserExecCapability()
        existing_page = _make_page()
        cap.bind_page(_PROFILE, existing_page)

        connector = MagicMock()
        conn = MagicMock()
        conn.__aenter__ = AsyncMock(return_value=_make_page())
        conn.__aexit__ = AsyncMock(return_value=None)
        connector.connect_cdp.return_value = conn

        orch = BrowserExecOrchestrator(exec_capability=cap, connector=connector)
        request = BrowserExecRequest(
            op="page_info",
            profile=_PROFILE,
            attach_only=True,
            cdp_port=PortNumber(9222),
        )
        response = orch.execute(request)

        assert response.ok is True
        # Connector should NOT have been called because page was already bound
        connector.connect_cdp.assert_not_called()


class TestAttachOnlyRequestFields:
    """Verify BrowserExecRequest carries attach_only / cdp_port fields."""

    def test_request_defaults_to_attach_only_false(self) -> None:
        request = BrowserExecRequest(op="page_info", profile="p")
        assert request.attach_only is False
        assert request.cdp_port is None

    def test_request_accepts_attach_only_and_cdp_port(self) -> None:
        request = BrowserExecRequest(
            op="page_info",
            profile="p",
            attach_only=True,
            cdp_port=PortNumber(9222),
        )
        assert request.attach_only is True
        assert request.cdp_port == PortNumber(9222)
