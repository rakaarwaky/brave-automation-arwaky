"""9router provider-connection feature module.

Note: the directory is named ``9router`` but Python package names cannot start
with a digit, so this package is imported via ``importlib`` as
``modules.9router`` (its submodules use relative imports internally).

All 9router layers live flat in ``modules/9router/src`` (agent_*,
capabilities_*, its own contract_*, taxonomy_*, utility_*, root_*). The
parent package re-declares the whole public surface, mirroring the
``src/__init__.py`` so the digit-safe alias ``modules.feature_9router``
(registered in ``modules/shared/src/__init__.py``) exposes the same symbols.
"""

from importlib import import_module as _import_module

_src = _import_module("modules.9router.src")

AgyNineRouterAutomation = _src.AgyNineRouterAutomation
ClineNineRouterAutomation = _src.ClineNineRouterAutomation
KilocodeNineRouterAutomation = _src.KilocodeNineRouterAutomation
NineRouterContainer = _src.NineRouterContainer
NineRouterOrchestrator = _src.NineRouterOrchestrator

__all__ = [
    "AgyNineRouterAutomation",
    "ClineNineRouterAutomation",
    "KilocodeNineRouterAutomation",
    "NineRouterContainer",
    "NineRouterOrchestrator",
]
