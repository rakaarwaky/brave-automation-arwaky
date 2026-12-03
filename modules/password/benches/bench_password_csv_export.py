"""Benchmark: password lister instantiation throughput."""

from __future__ import annotations

from time import perf_counter

from modules.password.src.capabilities_password_lister import PasswordLister


def bench_instantiate() -> float:
    start = perf_counter()
    for _ in range(100):
        PasswordLister()
    return perf_counter() - start


if __name__ == "__main__":
    print(f"100 instantiations: {bench_instantiate():.4f}s")
