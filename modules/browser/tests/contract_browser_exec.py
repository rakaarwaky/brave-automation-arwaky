"""Contract: IBrowserAggregate and IBrowserExecProtocol for the merged browser orchestrator."""

from __future__ import annotations

from typing import get_args
from unittest.mock import AsyncMock, MagicMock

import pytest
from modules.browser.src.agent_browser_orchestrator import BrowserOrchestrator
from modules.browser.src.capabilities_browser_executor import BrowserExecCapability
from modules.shared.src.browser.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.browser.contract_browser_protocol import IBrowserExecProtocol

from modules.shared.src.common.taxonomy_common_error import BraveBrowserError
from modules.shared.src.common.taxonomy_common_vo import (
    BrowserExecOp,
    BrowserExecRequest,
    BrowserExecResponse,
)

_ALL_OPS: tuple[BrowserExecOp, ...] = (
    "new_tab",
    "goto_url",
    "page_info",
    "click_at_xy",
    "type_text",
    "js",
    "cdp",
    "wait_for_load",
    "list_tabs",
    "screenshot",
)


def _bound_page() -> MagicMock:
    page = MagicMock()
    page.viewport_size = {"width": 800, "height": 600}
    page.url = "https://example.com/"
    page.title = AsyncMock(return_value="Example")
    page.goto = AsyncMock()
    page.mouse.click = AsyncMock()
    page.keyboard.type = AsyncMock()
    page.evaluate = AsyncMock(return_value=42)
    page.wait_for_load_state = AsyncMock()
    page.screenshot = AsyncMock(return_value=b"\x89PNG")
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
    return page


def _bound_capability(profile: str = "profile-1") -> BrowserExecCapability:
    cap = BrowserExecCapability()
    cap.bind_page(profile, _bound_page())
    return cap


def _orchestrator_with_bound_page() -> BrowserOrchestrator:
    return BrowserOrchestrator(
        resolver=MagicMock(),
        selector=MagicMock(),
        executor=MagicMock(),
        connector=MagicMock(),
        exec_capability=_bound_capability(),
    )


class TestBrowserExecAggregateContract:
    """Verify BrowserOrchestrator satisfies IBrowserAggregate."""

    def test_orchestrator_implements_aggregate(self) -> None:
        assert issubclass(BrowserOrchestrator, IBrowserAggregate)

    def test_capability_implements_protocol(self) -> None:
        assert issubclass(BrowserExecCapability, IBrowserExecProtocol)

    def test_all_aggregate_abstract_methods_implemented(self) -> None:
        abstract = {
            name
            for name, method in vars(IBrowserAggregate).items()
            if getattr(method, "__isabstractmethod__", False)
        }
        for name in abstract:
            assert hasattr(BrowserOrchestrator, name), f"missing {name}"
            method = getattr(BrowserOrchestrator, name)
            assert not getattr(method, "__isabstractmethod__", False), (
                f"{name} still abstract"
            )

    def test_all_protocol_abstract_methods_implemented(self) -> None:
        abstract = {
            name
            for name, method in vars(IBrowserExecProtocol).items()
            if getattr(method, "__isabstractmethod__", False)
        }
        for name in abstract:
            assert hasattr(BrowserExecCapability, name), f"missing {name}"
            method = getattr(BrowserExecCapability, name)
            assert not getattr(method, "__isabstractmethod__", False), (
                f"{name} still abstract"
            )

    def test_all_ops_matches_browser_exec_op_literal(self) -> None:
        assert set(_ALL_OPS) == set(get_args(BrowserExecOp))


class TestBrowserExecExecute:
    """Verify execute_exec_request() returns a BrowserExecResponse for each op type."""

    def test_execute_exec_request_returns_response_for_each_op(self) -> None:
        requests = [
            BrowserExecRequest(
                op="new_tab", profile="profile-1", url="https://example.com/"
            ),
            BrowserExecRequest(
                op="goto_url", profile="profile-1", url="https://example.com/"
            ),
            BrowserExecRequest(op="page_info", profile="profile-1"),
            BrowserExecRequest(op="click_at_xy", profile="profile-1", x=10, y=20),
            BrowserExecRequest(op="type_text", profile="profile-1", text="hello"),
            BrowserExecRequest(op="js", profile="profile-1", code="1+1"),
            BrowserExecRequest(
                op="cdp",
                profile="profile-1",
                method="Network.getCookies",
                params={},
            ),
            BrowserExecRequest(op="wait_for_load", profile="profile-1"),
            BrowserExecRequest(op="list_tabs", profile="profile-1"),
            BrowserExecRequest(op="screenshot", profile="profile-1"),
        ]
        assert {r.op for r in requests} == set(_ALL_OPS)
        for request in requests:
            orch = _orchestrator_with_bound_page()
            response = orch.execute_exec_request(request)
            assert isinstance(response, BrowserExecResponse)
            assert response.ok is True
            assert response.op == request.op
            assert response.profile == request.profile

    def test_execute_exec_request_returns_ok_false_when_no_page_bound(self) -> None:
        orch = BrowserOrchestrator(
            resolver=MagicMock(),
            selector=MagicMock(),
            executor=MagicMock(),
            connector=MagicMock(),
            exec_capability=BrowserExecCapability(),
        )
        request = BrowserExecRequest(op="page_info", profile="unbound")
        response = orch.execute_exec_request(request)
        assert isinstance(response, BrowserExecResponse)
        assert response.ok is False
        assert response.payload is None
        assert response.error is not None

    def test_execute_exec_request_returns_ok_false_for_unknown_op(self) -> None:
        orch = _orchestrator_with_bound_page()
        request = BrowserExecRequest(
            op="__unknown_op__",  # type: ignore[arg-type]
            profile="profile-1",
        )
        response = orch.execute_exec_request(request)
        assert isinstance(response, BrowserExecResponse)
        assert response.ok is False
        assert response.error is not None


class TestBrowserExecGetPage:
    """Verify get_page() behavior."""

    def test_get_page_raises_when_no_page_bound(self) -> None:
        orch = BrowserOrchestrator(
            resolver=MagicMock(),
            selector=MagicMock(),
            executor=MagicMock(),
            connector=MagicMock(),
            exec_capability=BrowserExecCapability(),
        )
        with pytest.raises(BraveBrowserError):
            orch.get_page("unbound")

    def test_get_page_returns_page_info_dict_when_page_bound(self) -> None:
        orch = _orchestrator_with_bound_page()
        info = orch.get_page("profile-1")
        assert isinstance(info, dict)
        assert info["url"] == "https://example.com/"
        assert info["title"] == "Example"
        assert info["width"] == 800
        assert info["height"] == 600

    def test_get_page_for_profile_delegates_to_get_page(self) -> None:
        orch = _orchestrator_with_bound_page()
        info = orch.get_page_for_profile("profile-1")
        assert isinstance(info, dict)
        assert info["url"] == "https://example.com/"
