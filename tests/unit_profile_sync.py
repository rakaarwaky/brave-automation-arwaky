"""Unit tests for Brave Profile Sync Automation capability (FR-005).

Tests sync code validation, page interactions, orchestration, and CLI options.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from modules.cli.src.surface_cli_router import build_cli_parser
from modules.profile.src.agent_profile_orchestrator import ProfileOrchestrator
from modules.profile.src.capabilities_profile_sync import ProfileSyncAutomation
from modules.profile.src.contract_profile_protocol import (
    IProfileExporterProtocol,
    IProfileImporterProtocol,
    IProfileListerProtocol,
    IProfileResetterProtocol,
    IProfileSyncProtocol,
)
from modules.browser.src.contract_browser_aggregate import IBrowserAggregate
from modules.shared.src.taxonomy_common_error import (
    BraveAutomationError,
)
from modules.shared.src.taxonomy_common_vo import ProfileRequest

VALID_24_WORDS = "apple banana cherry date elderberry fig grape honeydew kiwi lemon mango nectarine orange papaya quince raspberry strawberry tangerine uva vanilla watermelon xigua yam zucchini"
INVALID_CODE = "apple banana cherry"


class TestProfileSyncAutomation:
    """Unit tests for concrete ProfileSyncAutomation capability."""

    def test_init_and_repr(self) -> None:
        syncer = ProfileSyncAutomation(default_timeout_ms=20000)
        assert "ProfileSyncAutomation" in repr(syncer)
        assert "20000" in repr(syncer)

    def test_join_sync_chain_invalid_code_length(self) -> None:
        syncer = ProfileSyncAutomation()
        mock_page = MagicMock()

        async def _run() -> None:
            with pytest.raises(BraveAutomationError, match="Invalid Brave sync code"):
                await syncer.join_sync_chain(page=mock_page, sync_code=INVALID_CODE)

        import asyncio

        asyncio.run(_run())

    def test_join_sync_chain_success(self) -> None:
        syncer = ProfileSyncAutomation()

        mock_page = MagicMock()
        mock_page.goto = AsyncMock()
        mock_page.evaluate = AsyncMock(return_value=True)

        # Mock leave_btn / view_code_btn for status check (initially not enrolled)
        mock_locator = MagicMock()
        mock_locator.count = AsyncMock(return_value=1)
        mock_locator.is_visible = AsyncMock(return_value=False)
        mock_first = MagicMock()
        mock_first.is_visible = AsyncMock(return_value=False)
        mock_first.click = AsyncMock()
        mock_first.fill = AsyncMock()
        mock_first.get_attribute = AsyncMock(return_value=None)
        mock_locator.first = mock_first
        mock_locator.nth = MagicMock(return_value=mock_first)

        mock_page.locator = MagicMock(return_value=mock_locator)

        async def _run() -> None:
            with patch(
                "modules.profile.src.utility_profile_sync._get_sync_status_impl",
                new_callable=AsyncMock,
                side_effect=[
                    {"is_enrolled": False, "status": "not_configured"},
                    {"is_enrolled": True, "status": "enrolled"},
                ],
            ):
                success = await syncer.join_sync_chain(
                    page=mock_page, sync_code=VALID_24_WORDS
                )
                assert success is True

        import asyncio

        asyncio.run(_run())

    def test_join_sync_chain_verification_fails(self) -> None:
        syncer = ProfileSyncAutomation()

        mock_page = MagicMock()
        mock_page.goto = AsyncMock()
        mock_page.evaluate = AsyncMock(return_value=True)

        mock_locator = MagicMock()
        mock_locator.count = AsyncMock(return_value=1)
        mock_locator.is_visible = AsyncMock(return_value=False)
        mock_first = MagicMock()
        mock_first.is_visible = AsyncMock(return_value=False)
        mock_first.click = AsyncMock()
        mock_locator.first = mock_first
        mock_page.locator = MagicMock(return_value=mock_locator)

        async def _run() -> None:
            with patch(
                "modules.profile.src.utility_profile_sync._get_sync_status_impl",
                new_callable=AsyncMock,
                side_effect=[
                    {"is_enrolled": False, "status": "not_configured"},
                    {"is_enrolled": False, "status": "not_configured"},
                ],
            ):
                success = await syncer.join_sync_chain(
                    page=mock_page, sync_code=VALID_24_WORDS
                )
                assert success is False

        import asyncio

        asyncio.run(_run())

    def test_get_or_create_sync_code_new_chain(self) -> None:
        syncer = ProfileSyncAutomation()

        mock_page = MagicMock()
        mock_page.goto = AsyncMock()
        mock_page.evaluate = AsyncMock(return_value=True)

        async def _run() -> None:
            with (
                patch(
                    "modules.profile.src.utility_profile_sync._navigate_to_sync_page",
                    new_callable=AsyncMock,
                ),
                patch(
                    "modules.profile.src.utility_profile_sync._extract_sync_code_from_modal",
                    new_callable=AsyncMock,
                    return_value=VALID_24_WORDS,
                ),
            ):
                mock_locator = MagicMock()
                mock_locator.count = AsyncMock(return_value=0)
                mock_first = MagicMock()
                mock_first.is_visible = AsyncMock(return_value=False)
                mock_first.click = AsyncMock()
                mock_locator.first = mock_first
                mock_page.locator = MagicMock(return_value=mock_locator)

                code = await syncer.get_or_create_sync_code(mock_page)
                assert code == VALID_24_WORDS

        import asyncio

        asyncio.run(_run())

    def test_get_sync_status(self) -> None:
        syncer = ProfileSyncAutomation()
        mock_page = MagicMock()
        mock_page.goto = AsyncMock()
        mock_page.evaluate = AsyncMock(return_value=True)

        async def _run() -> None:
            with patch(
                "modules.profile.src.utility_profile_sync._navigate_to_sync_page",
                new_callable=AsyncMock,
            ):
                mock_leave = MagicMock()
                mock_leave.count = AsyncMock(return_value=1)
                mock_leave.first.is_visible = AsyncMock(return_value=True)

                mock_page.locator = MagicMock(return_value=mock_leave)

                status = await syncer.get_sync_status(mock_page)
                assert status["is_enrolled"] is True
                assert status["status"] == "active"

        import asyncio

        asyncio.run(_run())


class TestProfileOrchestratorSync:
    """Unit tests for ProfileOrchestrator sync workflows."""

    def test_sync_profiles_without_syncer_raises(self) -> None:
        orchestrator = ProfileOrchestrator(
            lister=MagicMock(spec=IProfileListerProtocol),
            importer=MagicMock(spec=IProfileImporterProtocol),
            exporter=MagicMock(spec=IProfileExporterProtocol),
            resetter=MagicMock(spec=IProfileResetterProtocol),
            syncer=None,
        )
        response = orchestrator.execute(
            ProfileRequest(op="sync_profiles", source_profile="Default")
        )
        assert response.ok is False
        assert "Profile syncer capability not configured" in (response.error or "")

    def test_sync_profiles_success(self) -> None:
        mock_lister = MagicMock(spec=IProfileListerProtocol)
        mock_lister.discover_profiles.return_value = {
            "Default": {"name": "Default"},
            "Profile 1": {"name": "Profile 1"},
        }

        mock_syncer = MagicMock(spec=IProfileSyncProtocol)
        mock_syncer.get_or_create_sync_code = AsyncMock(return_value=VALID_24_WORDS)
        mock_syncer.join_sync_chain = AsyncMock(return_value=True)
        mock_syncer.count_joined_profiles = lambda outcomes: sum(
            1 for o in outcomes if o.get("status") == "joined"
        )

        mock_browser = MagicMock(spec=IBrowserAggregate)
        mock_context = MagicMock()
        mock_page = MagicMock()
        mock_context.__aenter__ = AsyncMock(return_value=mock_page)
        mock_context.__aexit__ = AsyncMock(return_value=None)
        mock_browser.execute.return_value = mock_context

        orchestrator = ProfileOrchestrator(
            lister=mock_lister,
            importer=MagicMock(spec=IProfileImporterProtocol),
            exporter=MagicMock(spec=IProfileExporterProtocol),
            resetter=MagicMock(spec=IProfileResetterProtocol),
            syncer=mock_syncer,
            browser_aggregate=mock_browser,
        )

        with patch(
            "modules.profile.src.agent_profile_orchestrator.resolve_profile_dir",
            side_effect=lambda p: p,
        ):
            result = orchestrator.execute(
                ProfileRequest(
                    op="sync_profiles",
                    source_profile="Default",
                    target_profiles=("Profile 1",),
                    sync_code=None,
                )
            ).payload

        assert result["source_profile"] == "Default"
        assert result["sync_code"] == VALID_24_WORDS
        assert result["total_targets"] == 2
        assert result["joined_count"] == 2
        source_outcome = next(
            o for o in result["outcomes"] if o["profile"] == "Default"
        )
        assert source_outcome["status"] == "joined"
        target_outcome = next(
            o for o in result["outcomes"] if o["profile"] == "Profile 1"
        )
        assert target_outcome["status"] == "joined"


class TestCliProfileSyncParser:
    """Validate CLI parser for baa profile sync."""

    def test_parser_profile_sync_defaults(self) -> None:
        parser = build_cli_parser()
        args = parser.parse_args(["profile", "sync"])
        assert args.command == "profile"
        assert args.profile_action == "sync"
        assert args.source == "Default"
        assert args.names == []
        assert args.code is None
        assert args.headless is False

    def test_parser_profile_sync_custom_flags(self) -> None:
        parser = build_cli_parser()
        args = parser.parse_args(
            [
                "profile",
                "sync",
                "Profile 1",
                "Profile 2",
                "--source",
                "MySource",
                "--code",
                VALID_24_WORDS,
                "--headless",
            ]
        )
        assert args.command == "profile"
        assert args.profile_action == "sync"
        assert args.source == "MySource"
        assert args.names == ["Profile 1", "Profile 2"]
        assert args.code == VALID_24_WORDS
        assert args.headless is True
