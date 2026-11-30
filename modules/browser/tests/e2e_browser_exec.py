"""E2E: full orchestrator flow for browser exec primitives."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

from modules.browser.src.agent_browser_orchestrator import BrowserOrchestrator
from modules.browser.src.capabilities_browser_executor import BrowserExecCapability

from modules.shared.src.common.taxonomy_common_vo import (
    BrowserExecRequest,
    BrowserExecResponse,
    PortNumber,
)

_PROFILE = "profile-1"


def _make_page() -> MagicMock:
    page = MagicMock()
    page.viewport_size = {"width": 1280, "height": 720}
    page.url = "https://example.com/"
    page.title = AsyncMock(return_value="Example")
    page.context = MagicMock()
    new_tab = MagicMock()
    new_tab.url = "https://example.com/"
    new_tab.title = AsyncMock(return_value="New Tab")
    new_tab.goto = AsyncMock()
    page.context.new_page = AsyncMock(return_value=new_tab)
    page.context.pages = [page]
    session = MagicMock()
    session.send = AsyncMock(return_value={})
    session.detach = AsyncMock()
    page.context.browser = MagicMock()
    page.context.browser.new_browser_cdp_session = AsyncMock(return_value=session)
    # Assign async methods last: they must exist before any awaited call.
    page.goto = AsyncMock()
    page.mouse.click = AsyncMock()
    page.keyboard.type = AsyncMock()
    page.evaluate = AsyncMock(return_value="eval-result")
    page.wait_for_load_state = AsyncMock()
    page.screenshot = AsyncMock(return_value=b"\x89PNG")
    return page


def _make_orchestrator() -> BrowserOrchestrator:
    cap = BrowserExecCapability()
    cap.bind_page(_PROFILE, _make_page())
    return BrowserOrchestrator(
        resolver=MagicMock(),
        selector=MagicMock(),
        executor=MagicMock(),
        connector=MagicMock(),
        exec_capability=cap,
    )


class TestBrowserExecE2E:
    """Exercise the full orchestrator flow against each op."""

    def test_each_op_returns_ok_response(self) -> None:
        requests = [
            BrowserExecRequest(
                op="new_tab", profile=_PROFILE, url="https://example.com/"
            ),
            BrowserExecRequest(
                op="goto_url", profile=_PROFILE, url="https://example.com/"
            ),
            BrowserExecRequest(op="page_info", profile=_PROFILE),
            BrowserExecRequest(op="click_at_xy", profile=_PROFILE, x=3, y=4),
            BrowserExecRequest(op="type_text", profile=_PROFILE, text="e2e"),
            BrowserExecRequest(op="js", profile=_PROFILE, code="1+1"),
            BrowserExecRequest(
                op="cdp",
                profile=_PROFILE,
                method="Network.getCookies",
                params={},
            ),
            BrowserExecRequest(op="wait_for_load", profile=_PROFILE),
            BrowserExecRequest(op="list_tabs", profile=_PROFILE),
            BrowserExecRequest(op="screenshot", profile=_PROFILE),
        ]
        for request in requests:
            orch = _make_orchestrator()
            response = orch.execute_exec_request(request)
            assert isinstance(response, BrowserExecResponse)
            assert response.ok is True
            assert response.op == request.op
            assert response.profile == request.profile
            assert response.error is None

    def test_ok_false_response_is_handled(self) -> None:
        orch = BrowserOrchestrator(
            resolver=MagicMock(),
            selector=MagicMock(),
            executor=MagicMock(),
            connector=MagicMock(),
            exec_capability=BrowserExecCapability(),
        )
        request = BrowserExecRequest(op="page_info", profile="no-session")
        response = orch.execute_exec_request(request)
        assert isinstance(response, BrowserExecResponse)
        assert response.ok is False
        assert response.payload is None
        assert response.error is not None

    def test_attach_only_and_cdp_port_flow_to_request(self) -> None:
        request = BrowserExecRequest(
            op="page_info",
            profile=_PROFILE,
            attach_only=True,
            cdp_port=PortNumber(9222),
        )
        assert request.attach_only is True
        assert request.cdp_port == 9222

        orch = _make_orchestrator()
        response = orch.execute_exec_request(request)
        # attach_only / cdp_port are request-level fields the capability does not
        # act on yet; the op still executes against the bound page.
        assert response.ok is True
        assert response.op == "page_info"
        assert response.profile == _PROFILE

    def test_get_page_for_profile_delegates_to_get_page(self) -> None:
        orch = _make_orchestrator()
        info = orch.get_page_for_profile(_PROFILE)
        assert isinstance(info, dict)
        assert info["url"] == "https://example.com/"
        assert info["title"] == "Example"

    def test_all_ops_return_response_types(self) -> None:
        orch = _make_orchestrator()
        cases: list[BrowserExecRequest] = [
            BrowserExecRequest(
                op="new_tab", profile=_PROFILE, url="https://example.com/"
            ),
            BrowserExecRequest(
                op="goto_url", profile=_PROFILE, url="https://example.com/"
            ),
            BrowserExecRequest(op="page_info", profile=_PROFILE),
            BrowserExecRequest(op="click_at_xy", profile=_PROFILE, x=1, y=2),
            BrowserExecRequest(op="type_text", profile=_PROFILE, text="hi"),
            BrowserExecRequest(op="js", profile=_PROFILE, code="1+1"),
            BrowserExecRequest(
                op="cdp",
                profile=_PROFILE,
                method="Network.getCookies",
                params={},
            ),
            BrowserExecRequest(op="wait_for_load", profile=_PROFILE),
            BrowserExecRequest(op="list_tabs", profile=_PROFILE),
            BrowserExecRequest(op="screenshot", profile=_PROFILE),
        ]
        for request in cases:
            orch = _make_orchestrator()
            response = orch.execute_exec_request(request)
            assert response.ok is True
            assert response.op == request.op
