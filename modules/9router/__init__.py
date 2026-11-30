"""9router provider-connection feature module.

Note: the directory is named ``9router`` but Python package names cannot start
with a digit, so this package is imported via ``importlib`` as
``modules.9router`` (its submodules use relative imports internally).
"""

# Import submodules lazily through the import system so that this package's
# ``__init__`` never performs a bare relative import of ``.src``. That keeps
# the module safe to import in any context (including pytest's test-collector,
# which execs ``modules/9router/__init__.py`` without a known parent package).
from importlib import import_module as _import_module

_NineRouterOrchestrator = _import_module(
    "modules.9router.src.agent_9router_orchestrator"
)
_NineRouterContainer = _import_module("modules.9router.src.root_9router_container")

AgyNineRouterAutomation = _import_module(
    "modules.9router.src.capabilities_agy_9router"
).AgyNineRouterAutomation
ClineNineRouterAutomation = _import_module(
    "modules.9router.src.capabilities_cline_9router"
).ClineNineRouterAutomation
KilocodeNineRouterAutomation = _import_module(
    "modules.9router.src.capabilities_kilocode_9router"
).KilocodeNineRouterAutomation
NineRouterOrchestrator = _NineRouterOrchestrator.NineRouterOrchestrator
NineRouterContainer = _NineRouterContainer.NineRouterContainer

__all__ = [
    "AgyNineRouterAutomation",
    "ClineNineRouterAutomation",
    "KilocodeNineRouterAutomation",
    "NineRouterContainer",
    "NineRouterOrchestrator",
]
