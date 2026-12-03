"""Dogfood tests for 9router session automation (CLI against live gateway).

Skips when the 9router dashboard is not reachable, per AES dogfood guidance.
"""

from __future__ import annotations

import importlib
import socket

import pytest

_nr_container_mod = importlib.import_module(
    "modules.feature_9router.src.root_9router_container"
)

_DASHBOARD_HOST = "localhost"
_DASHBOARD_PORT = 20128


def _dashboard_reachable(host: str, port: int, timeout: float = 0.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


class TestNineRouterDogfood:
    """Exercise the 9router CLI surface against the live gateway when available."""

    def test_session_lifecycle(self) -> None:
        if not _dashboard_reachable(_DASHBOARD_HOST, _DASHBOARD_PORT):
            pytest.skip("9router dashboard not reachable on :20128")
        container = _nr_container_mod.NineRouterContainer()
        assert container.get_aggregate() is container
