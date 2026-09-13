"""Brave Profile Sync Automation Capability (FR-005).

Automates Brave Sync Chain creation, joining, and data category configuration
via Chromium DevTools Protocol (CDP) and Playwright.
"""
from __future__ import annotations

import asyncio
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Final

if TYPE_CHECKING:
    from playwright.async_api import Page
else:
    try:
        from playwright.async_api import Page
    except ImportError:
        Page = object

from modules.shared.src.contract_profile_protocol import IProfileSyncProtocol
from modules.shared.src.taxonomy_common_error import BraveAutomationError
from modules.shared.src.utility_common_logger import logger

BRAVE_SYNC_URL: Final[str] = "brave://settings/braveSync"
BRAVE_SYNC_SETUP_URL: Final[str] = "brave://settings/braveSync/setup"


# ─── Block 1: Class Definition & Constructor ──────────────
class ProfileSyncAutomation(IProfileSyncProtocol):
    """Capability implementing Brave Sync Chain automation for browser profiles."""

    def __init__(self, default_timeout_ms: int = 15000) -> None:
        self._default_timeout_ms = default_timeout_ms

    # ─── Block 2: Protocol ABC Method Implementation ──────
    async def get_or_create_sync_code(
        self,
        page: Any,
        timeout_ms: int = 15000,
    ) -> str:
        """Retrieve existing 24-word sync code or start a new sync chain and return the code."""
        timeout = timeout_ms or self._default_timeout_ms
        return await _get_or_create_sync_code_impl(page, timeout)

    async def join_sync_chain(
        self,
        page: Any,
        sync_code: str,
        sync_everything: bool = True,
        custom_categories: Mapping[str, bool] | None = None,
        timeout_ms: int = 15000,
    ) -> bool:
        """Join an existing sync chain with the provided 24-word code and configure sync categories."""
        timeout = timeout_ms or self._default_timeout_ms
        return await _join_sync_chain_impl(
            page,
            sync_code=sync_code,
            sync_everything=sync_everything,
            custom_categories=custom_categories,
            timeout_ms=timeout,
        )

    async def get_sync_status(
        self,
        page: Any,
        timeout_ms: int = 10000,
    ) -> dict[str, Any]:
        """Check sync enrollment status and configured sync types on page."""
        timeout = timeout_ms or self._default_timeout_ms
        return await _get_sync_status_impl(page, timeout)

    # ─── Block 3: Dunder Methods, Factories, Helpers ──────
    def __repr__(self) -> str:
        return f"ProfileSyncAutomation(default_timeout_ms={self._default_timeout_ms})"


# ─────────────────────────────────────────────────────────
# Internal Implementation Helpers (Block 3 scope)
# ─────────────────────────────────────────────────────────

async def _navigate_to_sync_page(page: Any, timeout_ms: int) -> None:
    """Navigate page to Brave Sync settings page with retry."""
    try:
        await page.goto(BRAVE_SYNC_URL, timeout=timeout_ms, wait_until="domcontentloaded")
    except Exception as exc:
        logger.debug("Navigation to brave://settings/braveSync raised, retrying setup URL", error=str(exc))
        try:
            await page.goto(BRAVE_SYNC_SETUP_URL, timeout=timeout_ms, wait_until="domcontentloaded")
        except Exception as retry_exc:
            raise BraveAutomationError(f"Failed to navigate to Brave Sync settings: {retry_exc}") from retry_exc
    # Allow WebUI shadow DOM components to mount
    await asyncio.sleep(1.0)


async def _get_or_create_sync_code_impl(page: Any, timeout_ms: int) -> str:
    """Internal helper to acquire 24-word sync code from page."""
    await _navigate_to_sync_page(page, timeout_ms)

    # 1. Check if already in a sync chain
    view_code_btn = page.locator("text='View Sync Code', text='View sync code', button:has-text('View Sync Code')")
    if await view_code_btn.count() > 0 and await view_code_btn.first.is_visible():
        logger.info("Profile already in Sync Chain. Retrieving existing sync code...")
        await view_code_btn.first.click()
        await asyncio.sleep(0.8)
        code = await _extract_sync_code_from_modal(page)
        if code:
            return code

    # 2. Not in a sync chain: start a new sync chain
    start_chain_btn = page.locator(
        "text='Start a new sync chain', button:has-text('Start a new sync chain'), cr-button:has-text('Start a new sync chain')"
    )
    if await start_chain_btn.count() == 0 or not await start_chain_btn.first.is_visible():
        # Might already be on device selection or settings subpage
        logger.debug("Start chain button not immediately visible; scanning page state")

    if await start_chain_btn.count() > 0 and await start_chain_btn.first.is_visible():
        await start_chain_btn.first.click()
        await asyncio.sleep(0.8)

    # Select "Computer" device type if dialog is shown
    computer_btn = page.locator(
        "text='Computer', button:has-text('Computer'), div:has-text('Computer'), [aria-label*='Computer']"
    )
    if await computer_btn.count() > 0 and await computer_btn.first.is_visible():
        await computer_btn.first.click()
        await asyncio.sleep(0.8)

    code = await _extract_sync_code_from_modal(page)
    if not code:
        raise BraveAutomationError(
            "Failed to retrieve or generate 24-word Brave Sync Chain code from settings page."
        )

    # Click confirm / done / ok button if present in dialog
    confirm_btn = page.locator(
        "text='Confirm', text='Done', text='OK', button:has-text('Confirm'), button:has-text('Done')"
    )
    if await confirm_btn.count() > 0 and await confirm_btn.first.is_visible():
        try:
            await confirm_btn.first.click()
        except Exception:
            pass

    return code


async def _extract_sync_code_from_modal(page: Any) -> str:
    """Extract 24 words from input, textarea, or text content in modal."""
    # Method 1: Check textareas and inputs
    inputs = page.locator("textarea, input[type='text'], [role='textbox']")
    count = await inputs.count()
    for i in range(count):
        try:
            val = await inputs.nth(i).input_value()
            val_clean = " ".join(val.strip().split())
            if len(val_clean.split()) in (24, 25):
                return val_clean
        except Exception:
            continue

    # Method 2: Check evaluate query inside page / shadow roots
    js_extract = """() => {
        function findWords(root) {
            if (!root) return null;
            const elements = root.querySelectorAll ? root.querySelectorAll('*') : [];
            for (const el of elements) {
                if (el.value && typeof el.value === 'string') {
                    const words = el.value.trim().split(/\\s+/);
                    if (words.length === 24 || words.length === 25) return el.value.trim();
                }
                if (el.shadowRoot) {
                    const res = findWords(el.shadowRoot);
                    if (res) return res;
                }
            }
            return null;
        }
        return findWords(document.body);
    }"""
    try:
        extracted = await page.evaluate(js_extract)
        if extracted and len(extracted.split()) in (24, 25):
            return " ".join(extracted.split())
    except Exception as exc:
        logger.debug("JS shadow root sync code extraction failed", error=str(exc))

    # Method 3: Text content matching 24 words
    try:
        content = await page.content()
        import re
        matches = re.findall(r"\b(?:[a-z]{3,12}\s+){23,24}[a-z]{3,12}\b", content)
        if matches:
            return " ".join(matches[0].split())
    except Exception:
        pass

    return ""


async def _join_sync_chain_impl(
    page: Any,
    sync_code: str,
    sync_everything: bool = True,
    custom_categories: Mapping[str, bool] | None = None,
    timeout_ms: int = 15000,
) -> bool:
    """Internal helper to join an existing sync chain with 24-word code."""
    words = sync_code.strip().split()
    if len(words) not in (24, 25):
        raise BraveAutomationError(
            f"Invalid Brave sync code: expected 24 or 25 words, got {len(words)}"
        )

    await _navigate_to_sync_page(page, timeout_ms)

    # 1. If already synced, check if enrolled in this code or leave/rejoin
    status = await _get_sync_status_impl(page, timeout_ms=5000)
    if status.get("is_enrolled"):
        logger.info("Profile is already enrolled in a Sync Chain.")
        await _configure_sync_preferences(page, sync_everything, custom_categories)
        return True

    # 2. Click "I have a sync code"
    enter_code_btn = page.locator(
        "text='I have a sync code', button:has-text('I have a sync code'), cr-button:has-text('I have a sync code')"
    )
    if await enter_code_btn.count() == 0 or not await enter_code_btn.first.is_visible():
        # Check if code input is already visible
        pass
    else:
        await enter_code_btn.first.click()
        await asyncio.sleep(0.8)

    # 3. Enter sync code into textarea / input
    code_input = page.locator("textarea, input[type='text'], [role='textbox']")
    if await code_input.count() == 0:
        raise BraveAutomationError("Could not locate sync code input field on Brave Sync setup page.")

    # Fill the code
    target_input = code_input.first
    await target_input.fill(sync_code.strip())
    await asyncio.sleep(0.5)

    # 4. Confirm join
    confirm_btn = page.locator(
        "text='Confirm sync code', text='Confirm', button:has-text('Confirm'), cr-button:has-text('Confirm')"
    )
    if await confirm_btn.count() > 0 and await confirm_btn.first.is_visible():
        await confirm_btn.first.click()
        await asyncio.sleep(1.5)

    # 5. Configure sync preferences
    await _configure_sync_preferences(page, sync_everything, custom_categories)
    return True


async def _configure_sync_preferences(
    page: Any,
    sync_everything: bool,
    custom_categories: Mapping[str, bool] | None,
) -> None:
    """Configure 'Sync everything' or individual categories."""
    try:
        if sync_everything:
            # Look for "Sync everything" toggle or radio
            sync_all = page.locator(
                "text='Sync everything', [aria-label*='Sync everything'], cr-toggle[aria-label*='Sync everything']"
            )
            if await sync_all.count() > 0 and await sync_all.first.is_visible():
                is_checked = await sync_all.first.get_attribute("checked")
                if is_checked is None or is_checked.lower() == "false":
                    await sync_all.first.click()
                    await asyncio.sleep(0.5)
        elif custom_categories:
            customize_opt = page.locator("text='Customize sync', [aria-label*='Customize sync']")
            if await customize_opt.count() > 0 and await customize_opt.first.is_visible():
                await customize_opt.first.click()
                await asyncio.sleep(0.5)

            for cat, enabled in custom_categories.items():
                cat_toggle = page.locator(f"text='{cat}', [aria-label*='{cat}']")
                if await cat_toggle.count() > 0 and await cat_toggle.first.is_visible():
                    is_checked = await cat_toggle.first.get_attribute("checked")
                    currently_on = is_checked is not None and is_checked.lower() != "false"
                    if currently_on != enabled:
                        await cat_toggle.first.click()
                        await asyncio.sleep(0.2)
    except Exception as exc:
        logger.debug("Configuring sync preferences completed with notice", error=str(exc))


async def _get_sync_status_impl(page: Any, timeout_ms: int) -> dict[str, Any]:
    """Internal helper to inspect Brave Sync status from settings page."""
    try:
        await _navigate_to_sync_page(page, timeout_ms)
    except Exception:
        return {"is_enrolled": False, "status": "unknown"}

    leave_btn = page.locator("text='Leave sync chain', button:has-text('Leave sync chain')")
    view_code_btn = page.locator("text='View Sync Code', button:has-text('View Sync Code')")
    is_enrolled = (
        (await leave_btn.count() > 0 and await leave_btn.first.is_visible())
        or (await view_code_btn.count() > 0 and await view_code_btn.first.is_visible())
    )

    return {
        "is_enrolled": bool(is_enrolled),
        "status": "active" if is_enrolled else "not_configured",
    }

