"""Benchmark: free-port allocation throughput for the browser feature."""

from __future__ import annotations

from time import perf_counter

from modules.browser.src.capabilities_browser_selector import BrowserPortSelector


def bench_select_free_port() -> float:
    start = perf_counter()
    selector = BrowserPortSelector()
    for _ in range(100):
        selector.select_free_port()
    return perf_counter() - start


if __name__ == "__main__":
    print(f"allocate 100 ports: {bench_select_free_port():.4f}s")
