"""Profile Sync WebUI navigation and interaction helpers.

Stateless standalone functions for Brave Sync Chain automation; consumed by
modules/profile/src/utility_profile_sync.py.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from modules.shared.src.common.taxonomy_common_error import BraveAutomationError

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from playwright.async_api import Error as PlaywrightError
else:
    try:
        from playwright.async_api import Error as PlaywrightError
    except ImportError:
        PlaywrightError = RuntimeError

BRAVE_SYNC_URL: str = "brave://settings/braveSync"
BRAVE_SYNC_SETUP_URL: str = "brave://settings/braveSync/setup"

BRAVE_SYNC_URL: str = "brave://settings/braveSync"
BRAVE_SYNC_SETUP_URL: str = "brave://settings/braveSync/setup"

async def _navigate_to_sync_page(page: Any, timeout_ms: int) -> None:
    """Navigate page to Brave Sync settings page and activate the Sync tab."""
    target_urls = ["chrome://settings/braveSync", BRAVE_SYNC_URL, BRAVE_SYNC_SETUP_URL]
    last_err: Exception | None = None

    for url in target_urls:
        try:
            await page.goto(url, timeout=timeout_ms, wait_until="domcontentloaded")
            await asyncio.sleep(1.0)
            break
        except (
            PlaywrightError,
            TimeoutError,
            RuntimeError,
            TypeError,
            AttributeError,
        ) as exc:
            last_err = exc
            logger.debug(
                "Navigation to sync URL raised, trying alternative",
                url=url,
                error=str(exc),
            )
    else:
        if last_err:
            raise BraveAutomationError(
                f"Failed to navigate to Brave Sync settings: {last_err}"
            ) from last_err

    # Ensure the "Sync" menu item in settings sidebar is active
    try:
        js_activate_sync = """() => {
            function clickSyncTab(root) {
                if (!root) return false;
                const items = root.querySelectorAll ? root.querySelectorAll('a, [role="tab"], div, cr-ripple') : [];
                for (const item of items) {
                    const txt = (item.innerText || item.textContent || '').trim();
                    if (txt === 'Sync') {
                        item.click();
                        return true;
                    }
                }
                const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
                for (const c of all) {
                    if (c.shadowRoot && clickSyncTab(c.shadowRoot)) return true;
                }
                return false;
            }
            return clickSyncTab(document.body);
        }"""
        await page.evaluate(js_activate_sync)
        await asyncio.sleep(0.8)
    except (
        PlaywrightError,
        TimeoutError,
        RuntimeError,
        TypeError,
        AttributeError,
    ) as exc:
        logger.debug("Activating sync tab raised notice", error=str(exc))

    # Ensure setup subpage is opened if landing on manage-devices page
    try:
        js_open_subpage = """() => {
            const pageEl = document.querySelector('settings-ui')?.shadowRoot
                ?.querySelector('settings-main')?.shadowRoot
                ?.querySelector('settings-brave-sync-page-index')?.shadowRoot
                ?.querySelector('settings-brave-sync-manage-devices-page');
            const row = pageEl?.shadowRoot?.querySelector('#brave-sync-setup');
            if (row) {
                row.click();
                return true;
            }
            return false;
        }"""
        await page.evaluate(js_open_subpage)
        await asyncio.sleep(0.8)
    except (
        PlaywrightError,
        TimeoutError,
        RuntimeError,
        TypeError,
        AttributeError,
    ) as exc:
        logger.debug("Opening sync setup subpage raised notice", error=str(exc))

async def _wait_for_sync_ui(page: Any, timeout_s: float = 8.0) -> bool:
    """Wait for Brave Sync WebUI elements to be rendered across shadow DOM."""
    start = asyncio.get_running_loop().time()
    while asyncio.get_running_loop().time() - start < timeout_s:
        try:
            has_ui = await page.evaluate("""() => {
                function hasSyncElement(root) {
                    if (!root) return false;
                    const els = root.querySelectorAll ? root.querySelectorAll(
                        'settings-brave-sync-page-index, settings-brave-sync-manage-devices-page, settings-brave-sync-setup, cr-button, button'
                    ) : [];
                    for (const el of els) {
                        const txt = (el.textContent || '').toLowerCase();
                        if (txt.includes('sync') || txt.includes('chain')) return true;
                    }
                    const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
                    for (const child of all) {
                        if (child.shadowRoot && hasSyncElement(child.shadowRoot)) return true;
                    }
                    return false;
                }
                return hasSyncElement(document.body);
            }""")
            if has_ui:
                return True
        except (
            PlaywrightError,
            TimeoutError,
            RuntimeError,
            TypeError,
            AttributeError,
        ) as exc:
            logger.debug("Checking sync UI presence raised notice", error=str(exc))
        await asyncio.sleep(0.4)
    return False

async def _click_element_by_text(
    page: Any, texts: list[str], timeout_s: float = 4.0
) -> bool:
    """Find and click an element by text using Playwright locators and deep JS search."""
    start = asyncio.get_running_loop().time()
    while asyncio.get_running_loop().time() - start < timeout_s:
        for text in texts:
            try:
                loc = page.get_by_text(text, exact=False)
                if await loc.count() > 0 and await loc.first.is_visible():
                    await loc.first.click()
                    return True
            except (
                PlaywrightError,
                TimeoutError,
                RuntimeError,
                TypeError,
                AttributeError,
            ) as exc:
                logger.debug(
                    "Locator click by text raised notice", text=text, error=str(exc)
                )

            try:
                js_click = """(targetText) => {
                    function clickElement(root) {
                        if (!root) return false;
                        const els = root.querySelectorAll ? root.querySelectorAll('cr-button, button, a, div[role="button"], cr-link-row') : [];
                        for (const el of els) {
                            const tag = el.tagName.toLowerCase();
                            const t = (el.innerText || el.textContent || '').trim().toLowerCase();
                            if (t === targetText.toLowerCase() || (t.includes(targetText.toLowerCase()) && (tag === 'cr-button' || tag === 'button'))) {
                                const isVis = (el.offsetParent !== null) || (el.getBoundingClientRect && el.getBoundingClientRect().width > 0);
                                if (el.click && isVis) {
                                    el.click();
                                    return true;
                                }
                            }
                        }
                        const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
                        for (const child of all) {
                            if (child.shadowRoot) {
                                if (clickElement(child.shadowRoot)) return true;
                            }
                        }
                        return false;
                    }
                    return clickElement(document.body);
                }"""
                clicked = await page.evaluate(js_click, text)
                if clicked:
                    return True
            except (
                PlaywrightError,
                TimeoutError,
                RuntimeError,
                TypeError,
                AttributeError,
            ) as exc:
                logger.debug(
                    "JS click by text raised notice", text=text, error=str(exc)
                )

        await asyncio.sleep(0.4)
    return False

async def _click_element_by_selector(
    page: Any, selectors: list[str], timeout_s: float = 4.0
) -> bool:
    """Find and click an element by CSS selectors with polling."""
    start = asyncio.get_running_loop().time()
    while asyncio.get_running_loop().time() - start < timeout_s:
        for sel in selectors:
            try:
                loc = page.locator(sel)
                if await loc.count() > 0 and await loc.first.is_visible():
                    await loc.first.click()
                    return True
            except (
                PlaywrightError,
                TimeoutError,
                RuntimeError,
                TypeError,
                AttributeError,
            ) as exc:
                logger.debug(
                    "Locator click by selector raised notice",
                    selector=sel,
                    error=str(exc),
                )
        await asyncio.sleep(0.4)
    return False

async def _leave_sync_chain(page: Any, timeout_ms: int = 15000) -> bool:
    """Click 'Leave Sync Chain' on the current profile and confirm.

    Used when forcing a switch to a different chain: the profile must first
    leave its current chain so the setup page (with 'I have a Sync Code')
    reappears.

    Returns True if a leave action was triggered, False if the button was not
    found (nothing to leave).
    """
    js_click_leave = """() => {
        function clickLeave(root) {
            if (!root) return false;
            const btns = root.querySelectorAll ? root.querySelectorAll('cr-button, button') : [];
            for (const b of btns) {
                const txt = (b.innerText || b.textContent || '').trim();
                if (txt === 'Leave Sync Chain' || txt.includes('Leave Sync Chain')) {
                    b.click();
                    return true;
                }
            }
            const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
            for (const c of all) {
                if (c.shadowRoot && clickLeave(c.shadowRoot)) return true;
            }
            return false;
        }
        return clickLeave(document.body);
    }"""
    try:
        clicked = await page.evaluate(js_click_leave)
        if not clicked:
            clicked = await _click_element_by_text(
                page, ["Leave Sync Chain", "Leave sync chain"],
                timeout_s=4.0,
            )
    except (PlaywrightError, TimeoutError, RuntimeError, TypeError, AttributeError) as exc:
        logger.debug("_leave_sync_chain: click attempt raised notice", error=str(exc))
        return False
    if not clicked:
        logger.debug("_leave_sync_chain: 'Leave Sync Chain' button not found")
        return False

    # Confirm the leave dialog(s) if any appear.
    await asyncio.sleep(1.5)
    js_confirm = """() => {
        const all = document.querySelectorAll ? document.querySelectorAll('*') : [];
        for (const c of all) {
            if (c.shadowRoot) {
                const d = c.shadowRoot.querySelector
                    ? c.shadowRoot.querySelector('cr-dialog, [role=dialog], dialog')
                    : null;
                if (d && (d.open || d.getAttribute('open') === 'true')) {
                    const btns = d.querySelectorAll('cr-button, button');
                    for (const b of btns) {
                        const t = (b.innerText || b.textContent || '').trim();
                        if (t === 'Confirm' || t === 'OK' || t === 'Done' || t === 'Leave') {
                            b.click();
                        }
                    }
                }
            }
        }
    }"""
    try:
        await page.evaluate(js_confirm)
    except (PlaywrightError, TimeoutError, RuntimeError, TypeError, AttributeError) as exc:
        logger.debug("_leave_sync_chain: confirm attempt raised notice", error=str(exc))

    logger.info("_leave_sync_chain: left current chain, waiting for setup page")
    return True
async def _configure_sync_preferences(
    page: Any,
    sync_everything: bool,
    custom_categories: Mapping[str, bool] | None,
) -> None:
    """Configure 'Sync everything' or individual categories."""
    try:
        if sync_everything:
            js_sync_all = """() => {
                function selectSyncEverything(root) {
                    if (!root) return false;
                    let found = false;
                    // 1. Target cr-radio-button with name='sync-everything' or label
                    const radios = root.querySelectorAll ? root.querySelectorAll('cr-radio-button, [role="radio"]') : [];
                    for (const r of radios) {
                        const name = (r.getAttribute('name') || r.name || '').toLowerCase();
                        const txt = (r.innerText || r.textContent || '').trim().toLowerCase();
                        if (name === 'sync-everything' || txt.includes('sync everything')) {
                            if (r.click) r.click();
                            if (r.shadowRoot) {
                                const btn = r.shadowRoot.querySelector('#button, #circle, button');
                                if (btn && btn.click) btn.click();
                            }
                            found = true;
                        }
                    }
                    // 2. Also ensure category toggles are enabled
                    const toggles = root.querySelectorAll ? root.querySelectorAll('cr-toggle, [role="switch"]') : [];
                    for (const t of toggles) {
                        const aria = (t.getAttribute('aria-label') || '').toLowerCase();
                        if (aria.includes('sync everything') || t.id === 'syncAll') {
                            if (!t.checked && t.click) t.click();
                        } else {
                            const isChecked = t.checked || (t.getAttribute('aria-checked') === 'true');
                            const disabled = t.disabled || (t.getAttribute('aria-disabled') === 'true');
                            if (!isChecked && !disabled && t.click) {
                                t.click();
                            }
                        }
                    }
                    const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
                    for (const c of all) {
                        if (c.shadowRoot && selectSyncEverything(c.shadowRoot)) found = true;
                    }
                    return found;
                }
                return selectSyncEverything(document.body);
            }"""
            await page.evaluate(js_sync_all)
            await asyncio.sleep(0.5)
            await _click_element_by_text(page, ["Sync everything"], timeout_s=1.5)
        elif custom_categories:
            await _click_element_by_text(page, ["Customize sync"], timeout_s=3.0)
            await asyncio.sleep(0.5)

            for cat, enabled in custom_categories.items():
                cat_toggle = page.locator(f"[aria-label*='{cat}'], text='{cat}'")
                if await cat_toggle.count() > 0 and await cat_toggle.first.is_visible():
                    is_checked = await cat_toggle.first.get_attribute("checked")
                    currently_on = (
                        is_checked is not None and is_checked.lower() != "false"
                    )
                    if currently_on != enabled:
                        await cat_toggle.first.click()
                        await asyncio.sleep(0.2)
    except (
        PlaywrightError,
        TimeoutError,
        RuntimeError,
        TypeError,
        AttributeError,
    ) as exc:
        logger.debug(
            "Configuring sync preferences completed with notice", error=str(exc)
        )

