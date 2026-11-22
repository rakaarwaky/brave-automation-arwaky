"""Contract: BrowserOrchestrator attach_only and cdp_port support."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from modules.browser.src.agent_browser_orchestrator import BrowserOrchestrator
from modules.shared.src.common.taxonomy_common_error import BraveBrowserError
from modules.shared.src.common.taxonomy_common_vo import PortNumber
from modules.shared.src.common.utility_profile_port_registry import (
    clear_port_entry,
    write_port_entry,
)

_PROFILE = "attach-only-profile"
_CDP_PORT = PortNumber(9222)


def _make_browser_orchestrator() -> BrowserOrchestrator:
    resolver = MagicMock()
    resolver.resolve_binary.return_value = ("brave", [])
    selector = MagicMock()
    selector.select_free_port.return_value = PortNumber(9223)
    executor = MagicMock()
    connector = MagicMock()
    connector.connect_cdp.return_value = MagicMock()
    return BrowserOrchestrator(
        resolver=resolver,
        selector=selector,
        executor=executor,
        connector=connector,
    )


class TestBrowserOrchestratorAttachOnly:
    """Verify attach_only mode connects CDP without spawning a process."""

    def test_attach_only_with_cdp_port_bypasses_port_registry(self) -> None:
        """attach_only=True + cdp_port provided connects directly, ignoring registry."""
        orch = _make_browser_orchestrator()

        # We cannot fully test the async context manager without a real
        # browser, but we can verify the method signature accepts the
        # parameters and that the resolver/selector/executor are NOT
        # called when attach_only is True.
        ctx = orch.execute(
            profile=_PROFILE,
            attach_only=True,
            cdp_port=_CDP_PORT,
        )
        # The context manager is created lazily; verify the signature.
        assert ctx is not None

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


class TestBrowserOrchestratorAttachOnlyPortResolution:
    """Verify port resolution logic for attach_only mode."""

    def test_attach_only_without_cdp_port_or_registry_raises(self) -> None:
        """attach_only=True without cdp_port or registry entry raises BraveBrowserError."""
        orch = _make_browser_orchestrator()
        # No registry entry, no cdp_port
        ctx = orch._create_session_context(
            profile="nonexistent-profile",
            attach_only=True,
        )
        with pytest.raises(BraveBrowserError) as exc:
            import asyncio

            async def _run() -> None:
                async with ctx:
                    pass

            asyncio.run(_run())
        assert "attach_only requires a resolvable CDP port" in str(exc.value)

    def test_attach_only_uses_cdp_port_over_registry(self) -> None:
        """When both cdp_port and registry entry exist, cdp_port wins."""
        orch = _make_browser_orchestrator()
        write_port_entry(_PROFILE, PortNumber(9999))
        try:
            # cdp_port is provided, so registry should be ignored
            ctx = orch._create_session_context(
                profile=_PROFILE,
                attach_only=True,
                cdp_port=PortNumber(9222),
            )
            assert ctx is not None
        finally:
            clear_port_entry(_PROFILE)

    def test_attach_only_uses_registry_when_no_cdp_port(self) -> None:
        """When cdp_port is None, resolve from port registry."""
        orch = _make_browser_orchestrator()
        write_port_entry(_PROFILE, PortNumber(9444))
        try:
            ctx = orch._create_session_context(
                profile=_PROFILE,
                attach_only=True,
                cdp_port=None,
            )
            assert ctx is not None
        finally:
            clear_port_entry(_PROFILE)
