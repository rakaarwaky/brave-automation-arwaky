"""Benchmark: profile discovery against an empty user-data dir."""

from __future__ import annotations

from time import perf_counter

from modules.profile.src.capabilities_profile_lister import ProfileLister


def bench_discover_empty() -> float:
    start = perf_counter()
    for _ in range(100):
        ProfileLister().discover_profiles(user_data_dir="/nonexistent")
    return perf_counter() - start


if __name__ == "__main__":
    print(f"discover 100x (empty): {bench_discover_empty():.4f}s")
