"""Unit: BrowserExecCapability and BrowserOrchestrator primitives."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from modules.browser.src.agent_browser_orchestrator import (
    BrowserOrchestrator,
)
from modules.browser.src.capabilities_browser_executor import BrowserExecCapability

from modules.shared.src.common.taxonomy_common_error import BraveBrowserError

_PROFILE = "profile-1"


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
    return page


def _make_capability(page: MagicMock | None = None) -> BrowserExecCapability:
    cap = BrowserExecCapability()
    cap.bind_page(_PROFILE, page if page is not None else _make_page())
    return cap


def _make_orchestrator(
    page: MagicMock | None = None,
) -> BrowserOrchestrator:
    cap = _make_capability(page)
    return BrowserOrchestrator(
        resolver=MagicMock(),
        selector=MagicMock(),
        executor=MagicMock(),
        connector=MagicMock(),
        exec_capability=cap,
    )


class TestPageLifecycle:
    """bind_page / release_page / has_page lifecycle."""

    def test_bind_page_marks_has_page_true(self) -> None:
        cap = BrowserExecCapability()
        assert cap.has_page(_PROFILE) is False
        cap.bind_page(_PROFILE, _make_page())
        assert cap.has_page(_PROFILE) is True

    def test_release_page_marks_has_page_false(self) -> None:
        cap = _make_capability()
        assert cap.has_page(_PROFILE) is True
        cap.release_page(_PROFILE)
        assert cap.has_page(_PROFILE) is False

    def test_release_unknown_profile_is_noop(self) -> None:
        cap = _make_capability()
        cap.release_page("never-bound")
        assert cap.has_page(_PROFILE) is True


class TestBrowserExecPrimitives:
    """Verify each primitive dispatches to the Playwright Page API."""

    def test_new_tab_calls_new_page(self) -> None:
        page = _make_page()
        new_tab = MagicMock()
        new_tab.url = "https://example.com/new"
        new_tab.title = AsyncMock(return_value="New Tab")
        new_tab.goto = AsyncMock()
        page.context.new_page = AsyncMock(return_value=new_tab)
        cap = _make_capability(page)

        result = cap.new_tab(_PROFILE, "https://example.com/new")

        assert result["url"] == "https://example.com/new"
        assert result["title"] == "New Tab"
        page.context.new_page.assert_awaited_once()
        new_tab.goto.assert_awaited_once_with(
            "https://example.com/new", wait_until="domcontentloaded"
        )
        assert cap.has_page(_PROFILE) is True

    def test_goto_url_calls_page_goto(self) -> None:
        page = _make_page()
        cap = _make_capability(page)

        result = cap.goto_url(_PROFILE, "https://example.com/")

        page.goto.assert_awaited_once_with(
            "https://example.com/", wait_until="domcontentloaded"
        )
        assert result == {"url": "https://example.com/"}

    def test_page_info_returns_url_title_width_height(self) -> None:
        page = _make_page()
        cap = _make_capability(page)

        result = cap.page_info(_PROFILE)

        assert result["url"] == "https://example.com/page"
        assert result["title"] == "Example Page"
        assert result["width"] == 1024
        assert result["height"] == 768
        page.title.assert_awaited_once()

    def test_click_at_xy_calls_mouse_click(self) -> None:
        page = _make_page()
        cap = _make_capability(page)

        result = cap.click_at_xy(_PROFILE, 15, 25)

        page.mouse.click.assert_awaited_once_with(15, 25)
        assert result == {"x": 15, "y": 25}

    def test_type_text_calls_keyboard_type(self) -> None:
        page = _make_page()
        cap = _make_capability(page)

        result = cap.type_text(_PROFILE, "hello")

        page.keyboard.type.assert_awaited_once_with("hello")
        assert result == {"length": 5}

    def test_js_calls_page_evaluate(self) -> None:
        page = _make_page()
        cap = _make_capability(page)

        result = cap.js(_PROFILE, "1 + 1")

        page.evaluate.assert_awaited_once_with("1 + 1")
        assert result == {"result": "eval-result"}

    def test_wait_for_load_calls_wait_for_load_state(self) -> None:
        page = _make_page()
        cap = _make_capability(page)

        result = cap.wait_for_load(_PROFILE)

        page.wait_for_load_state.assert_awaited_once_with("load")
        assert result == {"url": "https://example.com/page"}

    def test_list_tabs_returns_tab_info_dicts(self) -> None:
        page = _make_page()
        tab_a = MagicMock()
        tab_a.url = "https://a.example/"
        tab_a.title = AsyncMock(return_value="A")
        tab_b = MagicMock()
        tab_b.url = "https://b.example/"
        tab_b.title = AsyncMock(return_value="B")
        page.context.pages = [tab_a, tab_b]
        cap = _make_capability(page)

        result = cap.list_tabs(_PROFILE)

        tabs = result["tabs"]
        assert len(tabs) == 2
        assert tabs[0]["url"] == "https://a.example/"
        assert tabs[0]["title"] == "A"
        assert tabs[1]["url"] == "https://b.example/"
        assert tabs[1]["title"] == "B"

    def test_cdp_calls_session_send(self) -> None:
        page = _make_page()
        session = MagicMock()
        session.send = AsyncMock(return_value={"ok": True})
        session.detach = AsyncMock()
        page.context.browser = MagicMock()
        page.context.browser.new_browser_cdp_session = AsyncMock(return_value=session)
        cap = _make_capability(page)

        result = cap.cdp(_PROFILE, "Network.getCookies", {"urls": []})

        page.context.browser.new_browser_cdp_session.assert_awaited_once_with(page)
        session.send.assert_awaited_once_with("Network.getCookies", {"urls": []})
        session.detach.assert_awaited_once()
        assert result == {"method": "Network.getCookies", "result": {"ok": True}}

    def test_cdp_raises_when_no_browser_context(self) -> None:
        page = _make_page()
        page.context.browser = None
        cap = _make_capability(page)

        with pytest.raises(BraveBrowserError) as exc:
            cap.cdp(_PROFILE, "Network.getCookies")
        assert "no associated browser context" in str(exc.value)


class TestRequirePage:
    """_require_page raises BraveBrowserError outside an active session."""

    def test_primitive_raises_outside_session(self) -> None:
        cap = BrowserExecCapability()
        with pytest.raises(BraveBrowserError) as exc:
            cap.page_info("unbound")
        assert "No active browser session" in str(exc.value)


class TestOrchestratorDelegation:
    """BrowserOrchestrator forwards to the bound capability."""

    def test_orchestrator_bind_release_lifecycle(self) -> None:
        orch = _make_orchestrator()
        orch.bind_page(_PROFILE, _make_page())
        info = orch.get_page(_PROFILE)
        assert isinstance(info, dict)
        assert info["url"] == "https://example.com/page"
        orch.release_page(_PROFILE)
        with pytest.raises(BraveBrowserError):
            orch.get_page(_PROFILE)
