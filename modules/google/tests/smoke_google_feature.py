"""
Smoke test for the Google feature: module imports and public wiring.

Kept minimal so it runs without Playwright or a live browser.
"""

from __future__ import annotations

import importlib


class TestGoogleSmoke:
    """Verify the Google feature package imports cleanly."""

    def test_module_imports(self) -> None:
        for name in (
            "modules.google",
            "modules.google.src",
            "modules.google.src.agent_google_orchestrator",
            "modules.google.src.root_google_container",
        ):
            assert importlib.import_module(name) is not None

    def test_public_classes_present(self) -> None:
        from modules.google.src.agent_google_orchestrator import GoogleOrchestrator
        from modules.google.src.root_google_container import GoogleContainer

        assert GoogleOrchestrator is not None
        assert GoogleContainer is not None
