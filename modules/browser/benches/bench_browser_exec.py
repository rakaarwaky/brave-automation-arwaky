"""Benchmark: browser exec primitive throughput on a mocked Playwright page."""

from __future__ import annotations

from time import perf_counter
from typing import Any
from unittest.mock import AsyncMock, MagicMock

from modules.browser.src.capabilities_browser_executor import BrowserExecCapability

_ITERATIONS = 100
_PROFILE = "bench-profile"


def _make_page() -> MagicMock:
    """Build a MagicMock that mimics the Playwright Page async surface."""
    page = MagicMock()
    page.viewport_size = {"width": 800, "height": 600}
    page.url = "https://example.com/"
    page.title = AsyncMock(return_value="Bench")
    page.context = MagicMock()
    new_tab = MagicMock()
    new_tab.url = "https://example.com/new"
    new_tab.title = AsyncMock(return_value="New Tab")
    new_tab.goto = AsyncMock()
    new_tab.context = MagicMock()
    new_tab.context.new_page = AsyncMock(return_value=new_tab)
    new_tab.context.pages = [new_tab]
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
    page.evaluate = AsyncMock(return_value=1)
    page.wait_for_load_state = AsyncMock()
    page.screenshot = AsyncMock(return_value=b"\x89PNG")
    return page


def _time(call: Any) -> tuple[float, float, float]:
    """Run ``call`` ``_ITERATIONS`` times; return (min, avg, max) seconds."""
    samples: list[float] = []
    for _ in range(_ITERATIONS):
        start = perf_counter()
        call()
        samples.append(perf_counter() - start)
    return min(samples), sum(samples) / len(samples), max(samples)


def bench_page_info() -> tuple[float, float, float]:
    cap = BrowserExecCapability()
    cap.bind_page(_PROFILE, _make_page())
    return _time(lambda: cap.page_info(_PROFILE))


def bench_new_tab() -> tuple[float, float, float]:
    cap = BrowserExecCapability()
    cap.bind_page(_PROFILE, _make_page())
    return _time(lambda: cap.new_tab(_PROFILE, "https://example.com/new"))


def bench_goto_url() -> tuple[float, float, float]:
    cap = BrowserExecCapability()
    cap.bind_page(_PROFILE, _make_page())
    return _time(lambda: cap.goto_url(_PROFILE, "https://example.com/"))


def _print_result(name: str, stats: tuple[float, float, float]) -> None:
    lo, avg, hi = stats
    print(
        f"{name:<12} "
        f"min={lo * 1000:.3f}ms "
        f"avg={avg * 1000:.3f}ms "
        f"max={hi * 1000:.3f}ms "
        f"({_ITERATIONS} iters)"
    )


def main() -> None:
    print(f"browser_exec benchmark — {_ITERATIONS} iterations each (mocked page)")
    for name, fn in (
        ("page_info", bench_page_info),
        ("new_tab", bench_new_tab),
        ("goto_url", bench_goto_url),
    ):
        _print_result(name, fn())


if __name__ == "__main__":
    main()
