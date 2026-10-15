"""
Benchmark harness for the Google feature.

Measures the session-metadata fast paths that do not need a live browser.
Full login/logout regression benchmarks run against a real browser profile.
"""

from __future__ import annotations

from time import perf_counter

from modules.google.src.capabilities_google_session import GoogleSessionStorage


def bench_list_saved_sessions_empty() -> float:
    """Time listing saved sessions when the store is absent."""
    start = perf_counter()
    GoogleSessionStorage().list_saved_sessions(session_dir="/nonexistent")
    return perf_counter() - start


if __name__ == "__main__":
    print(f"list_saved_sessions(empty store): {bench_list_saved_sessions_empty():.4f}s")
