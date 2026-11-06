"""
Browser Feature Module.

Re-exports public API from the internal src/ implementation.
"""

from __future__ import annotations

import sys

from . import src as brave

# Submodule backwards-compatibility aliases
sys.modules["modules.browser.brave"] = brave
sys.modules["modules.browser.src.brave"] = brave
sys.modules["modules.browser.src.capabilities_browser_driver"] = brave

BraveConnection = brave.BraveConnection
BraveProcessManager = brave.BraveProcessManager
BrowserBinaryResolver = brave.BrowserBinaryResolver
BrowserCdpConnector = brave.BrowserCdpConnector
BrowserContainer = brave.BrowserContainer
BrowserOrchestrator = brave.BrowserOrchestrator
BrowserPortSelector = brave.BrowserPortSelector
BrowserProcessExecutor = brave.BrowserProcessExecutor
detect_browser_bin = brave.detect_browser_bin
find_free_port = brave.find_free_port

__all__ = [
    "BraveConnection",
    "BraveProcessManager",
    "BrowserBinaryResolver",
    "BrowserCdpConnector",
    "BrowserContainer",
    "BrowserOrchestrator",
    "BrowserPortSelector",
    "BrowserProcessExecutor",
    "brave",
    "detect_browser_bin",
    "find_free_port",
]
