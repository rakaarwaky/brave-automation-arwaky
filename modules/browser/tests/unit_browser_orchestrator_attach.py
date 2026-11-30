"""Contract: BrowserOrchestrator attach_only and cdp_port support."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest
from modules.browser.src.agent_browser_orchestrator import BrowserOrchestrator
from modules.shared.src.common.utility_profile_port_registry import (
    clear_port_entry,
    read_port_entry,
    write_port_entry,
)

from modules.shared.src.common.taxonomy_common_error import BraveBrowserError
from modules.shared.src.common.taxonomy_common_vo import PortNumber

_PROFILE = "attach-only-profile"
_CDP_PORT = PortNumber(9222)
_REGISTRY_PORT = PortNumber(9444)


def _make_browser_orchestrator() -> BrowserOrchestrator:
    resolver = MagicMock()
    resolver.resolve_binary.return_value = ("brave", [])
    selector = MagicMock()
    selector.select_free_port.return_value = PortNumber(9223)
    executor = MagicMock()
    connector = MagicMock()
    connector.connect_cdp.return_value = AsyncMock()
    connector.connect_cdp.return_value.__aenter__ = AsyncMock(return_value=MagicMock())
    connector.connect_cdp.return_value.__aexit__ = AsyncMock(return_value=None)
    return BrowserOrchestrator(
        resolver=resolver,
        selector=selector,
        executor=executor,
        connector=connector,
    )


async def _run_ctx(ctx) -> None:
    async with ctx:
        pass


class TestBrowserOrchestratorAttachOnly:
    """Verify attach_only mode connects CDP without spawning a process."""

    def test_execute_accepts_attach_only_and_cdp_port(self) -> None:
        """IBrowserAggregate.execute signature must accept attach_only and cdp_port."""
        orch = _make_browser_orchestrator()
        # This should not raise TypeError
        orch.execute(
            profile=_PROFILE,
            headless=True,
            attach_only=True,
            cdp_port=PortNumber(9222),
        )

    def test_execute_without_attach_only_is_unchanged(self) -> None:
        """Default (attach_only=False) behavior is unchanged."""
        orch = _make_browser_orchestrator()
        # Should accept the standard parameters without issue
        orch.execute(profile=_PROFILE, headless=False)

    def test_attach_only_connects_cdp_with_cdp_port(self) -> None:
        """attach_only=True + cdp_port: connect_cdp called with cdp_port, no spawn."""
        orch = _make_browser_orchestrator()
        ctx = orch.execute(
            profile=_PROFILE,
            attach_only=True,
            cdp_port=_CDP_PORT,
        )
        asyncio.run(_run_ctx(ctx))
        orch._connector.connect_cdp.assert_called_once_with(_CDP_PORT)  # type: ignore[attr-defined]
        # No process spawning in attach_only mode
        orch._resolver.resolve_binary.assert_not_called()  # type: ignore[attr-defined]
        orch._selector.select_free_port.assert_not_called()  # type: ignore[attr-defined]
        orch._executor.execute_process.assert_not_called()  # type: ignore[attr-defined]

    def test_attach_only_uses_registry_when_no_cdp_port(self) -> None:
        """When cdp_port is None, resolve from port registry and connect."""
        orch = _make_browser_orchestrator()
        write_port_entry(_PROFILE, _REGISTRY_PORT)
        try:
            ctx = orch._create_session_context(
                profile=_PROFILE,
                attach_only=True,
                cdp_port=None,
            )
            asyncio.run(_run_ctx(ctx))
            orch._connector.connect_cdp.assert_called_once_with(_REGISTRY_PORT)  # type: ignore[attr-defined]
            orch._resolver.resolve_binary.assert_not_called()  # type: ignore[attr-defined]
            orch._selector.select_free_port.assert_not_called()  # type: ignore[attr-defined]
            orch._executor.execute_process.assert_not_called()  # type: ignore[attr-defined]
        finally:
            clear_port_entry(_PROFILE)

    def test_attach_only_cdp_port_overrides_registry(self) -> None:
        """When both cdp_port and registry entry exist, cdp_port wins."""
        orch = _make_browser_orchestrator()
        write_port_entry(_PROFILE, _REGISTRY_PORT)
        try:
            ctx = orch.execute(
                profile=_PROFILE,
                attach_only=True,
                cdp_port=_CDP_PORT,
            )
            asyncio.run(_run_ctx(ctx))
            orch._connector.connect_cdp.assert_called_once_with(_CDP_PORT)  # type: ignore[attr-defined]
        finally:
            clear_port_entry(_PROFILE)

    def test_attach_only_without_cdp_port_or_registry_raises(self) -> None:
        """attach_only=True without cdp_port or registry entry raises BraveBrowserError."""
        orch = _make_browser_orchestrator()
        ctx = orch._create_session_context(
            profile="nonexistent-profile",
            attach_only=True,
        )
        with pytest.raises(BraveBrowserError) as exc:
            asyncio.run(_run_ctx(ctx))
        assert "attach_only requires a resolvable CDP port" in str(exc.value)

    def test_attach_only_teardown_only_disconnects(self) -> None:
        """Teardown disconnects CDP but does not terminate a process or clear registry."""
        orch = _make_browser_orchestrator()
        write_port_entry(_PROFILE, _CDP_PORT)
        try:
            ctx = orch.execute(
                profile=_PROFILE,
                attach_only=True,
                cdp_port=_CDP_PORT,
            )
            asyncio.run(_run_ctx(ctx))
            # We did not spawn a process: terminate_process must not be called
            orch._executor.terminate_process.assert_not_called()  # type: ignore[attr-defined]
            # Port registry entry is left intact (external process owns its lifecycle)
            assert read_port_entry(_PROFILE) == int(_CDP_PORT)
        finally:
            clear_port_entry(_PROFILE)
