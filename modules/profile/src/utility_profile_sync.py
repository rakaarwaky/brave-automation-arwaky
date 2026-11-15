"""Profile Sync chain join and status helpers for Brave Sync automation.

Stateless standalone functions only; consumed by capabilities_profile_sync.
"""

from __future__ import annotations

import asyncio
import logging
import re
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from modules.shared.src.common.taxonomy_common_error import BraveAutomationError
from modules.shared.src.common.utility_profile_sync_helpers import (
    _click_element_by_selector,
    _click_element_by_text,
    _configure_sync_preferences,
    _leave_sync_chain,
    _navigate_to_sync_page,
    _wait_for_sync_ui,
)

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from playwright.async_api import Error as PlaywrightError
else:
    try:
        from playwright.async_api import Error as PlaywrightError
    except ImportError:
        PlaywrightError = RuntimeError

async def _join_sync_chain_impl(
    page: Any,
    sync_code: str,
    sync_everything: bool = True,
    custom_categories: Mapping[str, bool] | None = None,
    timeout_ms: int = 15000,
    force: bool = False,
) -> bool:
    """Internal helper to join an existing sync chain with 24/25-word code."""
    words = sync_code.strip().split()
    if len(words) not in (24, 25):
        raise BraveAutomationError(
            f"Invalid Brave sync code: expected 24 or 25 words, got {len(words)}"
        )

    await _navigate_to_sync_page(page, timeout_ms)
    await _wait_for_sync_ui(page, timeout_s=6.0)

    # 1. If already synced, verify enrollment status.
    status = await _get_sync_status_impl(page, timeout_ms=5000)
    if not force and status.get("is_enrolled"):
        logger.info("Profile is already enrolled in a Sync Chain.")
        await _configure_sync_preferences(page, sync_everything, custom_categories)
        return True

    # 1b. Force-switch: leave existing chain if enrolled elsewhere.
    if force and status.get("is_enrolled"):
        logger.info("Force: leaving existing sync chain before joining new code...")
        left = await _leave_sync_chain(page, timeout_ms=timeout_ms)
        if left:
            await asyncio.sleep(1.5)
            await _navigate_to_sync_page(page, timeout_ms)
            await _wait_for_sync_ui(page, timeout_s=6.0)

    # 2. Click "I have a sync code"
    logger.info("Clicking 'I have a sync code'...")
    js_click_enter = """() => {
        function clickHaveCode(root) {
            if (!root) return false;
            const btns = root.querySelectorAll ? root.querySelectorAll('cr-button, button') : [];
            for (const b of btns) {
                const txt = (b.innerText || b.textContent || '').trim();
                if (txt.includes('I have a Sync Code') || txt.includes('i have a sync code')) {
                    b.click();
                    return true;
                }
            }
            const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
            for (const c of all) {
                if (c.shadowRoot && clickHaveCode(c.shadowRoot)) return true;
            }
            return false;
        }
        return clickHaveCode(document.body);
    }"""
    clicked_enter = await page.evaluate(js_click_enter)
    if not clicked_enter:
        clicked_enter = await _click_element_by_text(
            page,
            ["I have a Sync Code", "I have a sync code", "i have a sync code"],
            timeout_s=4.0,
        )

    await asyncio.sleep(1.5)

    # 3. Focus textarea and enter sync code using keyboard insert
    logger.info("Filling 24-word sync code into input field...")
    js_focus = """() => {
        function findTa(root) {
            if (!root) return null;
            const ta = root.querySelector ? root.querySelector('textarea.sync-code-text, textarea') : null;
            if (ta) return ta;
            const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
            for (const c of all) {
                if (c.shadowRoot) {
                    const r = findTa(c.shadowRoot);
                    if (r) return r;
                }
            }
            return null;
        }
        const ta = findTa(document.body);
        if (ta) {
            ta.focus();
            return true;
        }
        return false;
    }"""
    focused = await page.evaluate(js_focus)
    if not focused:
        raise BraveAutomationError(
            "Could not locate sync code input field on Brave Sync setup page."
        )

    # Insert text via keyboard for native input event registration
    insert_res = page.keyboard.insert_text(sync_code.strip())
    if asyncio.iscoroutine(insert_res) or hasattr(insert_res, "__await__"):
        await insert_res
    await asyncio.sleep(1.0)

    # 4. Confirm join
    logger.info("Submitting Sync Chain code...")
    js_confirm = """async (code) => {
        function findCodeDialog(root) {
            if (!root) return null;
            const d = root.querySelector ? root.querySelector('settings-brave-sync-code-dialog') : null;
            if (d) return d;
            const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
            for (const c of all) {
                if (c.shadowRoot) {
                    const res = findCodeDialog(c.shadowRoot);
                    if (res) return res;
                }
            }
            return null;
        }
        const cd = findCodeDialog(document.body);
        if (cd) {
            if (cd.syncBrowserProxy_ && typeof cd.syncBrowserProxy_.setSyncCode === 'function') {
                try {
                    await cd.syncBrowserProxy_.setSyncCode(code);
                    return true;
                } catch (e) {}
            }
            if (typeof cd.handleDone_ === 'function') {
                try {
                    cd.handleDone_();
                    return true;
                } catch (e) {}
            }
            const btns = cd.shadowRoot.querySelectorAll ? cd.shadowRoot.querySelectorAll('cr-button, button') : [];
            for (const b of btns) {
                const txt = (b.innerText || b.textContent || '').trim();
                if (txt === 'Confirm' || txt.includes('Confirm')) {
                    b.click();
                    return true;
                }
            }
        }
        return false;
    }"""
    clicked_confirm = await page.evaluate(js_confirm, sync_code.strip())
    if not clicked_confirm:
        clicked_confirm = await _click_element_by_text(
            page, ["Confirm", "Confirm sync code", "Confirm Code"], timeout_s=3.0
        )

    await asyncio.sleep(2.5)

    # 5. Handle security warning dialog if present
    js_confirm_sec = """() => {
        function findConfirmDialog(root) {
            if (!root) return null;
            const d = root.querySelectorAll ? root.querySelectorAll('cr-dialog') : [];
            for (const dlg of d) {
                if (dlg.open) {
                    const btns = dlg.querySelectorAll('cr-button, button');
                    for (const b of btns) {
                        const t = (b.innerText || b.textContent || '').trim();
                        if (t === 'Confirm' || t === 'OK' || t === 'Proceed' || t === 'Yes') {
                            b.click();
                            return true;
                        }
                    }
                }
            }
            const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
            for (const c of all) {
                if (c.shadowRoot && findConfirmDialog(c.shadowRoot)) return true;
            }
            return false;
        }
        return findConfirmDialog(document.body);
    }"""
    try:
        await page.evaluate(js_confirm_sec)
    except (
        PlaywrightError,
        TimeoutError,
        RuntimeError,
        TypeError,
        AttributeError,
    ) as exc:
        logger.debug("Secondary confirmation click raised notice", error=str(exc))

    await asyncio.sleep(1.0)

    # 5b. Handle any secondary security confirmation dialogs.
    for _ in range(4):
        more = await page.evaluate(
            """() => {
                function clickConfirmAll(root) {
                    let handled = false;
                    const dialogs = root.querySelectorAll ? root.querySelectorAll('cr-dialog') : [];
                    for (const dlg of dialogs) {
                        if (!dlg.open) continue;
                        const btns = dlg.querySelectorAll ? dlg.querySelectorAll('cr-button, button') : [];
                        for (const b of btns) {
                            const t = (b.innerText || b.textContent || '').trim();
                            if (['Confirm','OK','Proceed','Yes','Done','I understand'].includes(t)) {
                                b.click();
                                handled = true;
                            }
                        }
                    }
                    if (handled) return true;
                    const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
                    for (const c of all) {
                        if (c.shadowRoot && clickConfirmAll(c.shadowRoot)) return true;
                    }
                    return false;
                }
                return clickConfirmAll(document.body);
            }"""
        )
        if not more:
            break
        await asyncio.sleep(1.0)

    # Wait for dialog to dismiss
    start_wait = asyncio.get_running_loop().time()
    while asyncio.get_running_loop().time() - start_wait < 8.0:
        is_done = await page.evaluate("""() => {
            function findDialog(root) {
                if (!root) return null;
                const d = root.querySelector ? root.querySelector('settings-brave-sync-code-dialog') : null;
                if (d) return d;
                const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
                for (const c of all) {
                    if (c.shadowRoot) {
                        const res = findDialog(c.shadowRoot);
                        if (res) return res;
                    }
                }
                return null;
            }
            return !findDialog(document.body);
        }""")
        if is_done:
            break
        await asyncio.sleep(0.5)

    # 6. Configure sync preferences
    await _configure_sync_preferences(page, sync_everything, custom_categories)

    # 7. Verify enrollment after join.
    status_after = await _get_sync_status_impl(page, timeout_ms=5000)
    if not status_after.get("is_enrolled", False):
        logger.warning(
            "Sync join was executed but profile did not report active enrollment in sync chain."
        )
        return False

    return True

async def _get_or_create_sync_code_impl(page: Any, timeout_ms: int) -> str:
    """Internal helper to acquire 24/25-word sync code from page."""
    await _navigate_to_sync_page(page, timeout_ms)
    await _wait_for_sync_ui(page, timeout_s=6.0)

    # 1. Check if profile is already enrolled in a sync chain
    js_click_view = """() => {
        function clickView(root) {
            if (!root) return false;
            const btns = root.querySelectorAll ? root.querySelectorAll('cr-button, button') : [];
            for (const b of btns) {
                const txt = (b.innerText || b.textContent || '').trim();
                if (txt === 'View Sync Code' || txt.includes('View Sync Code')) {
                    b.click();
                    return true;
                }
            }
            const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
            for (const c of all) {
                if (c.shadowRoot && clickView(c.shadowRoot)) return true;
            }
            return false;
        }
        return clickView(document.body);
    }"""
    clicked_view = await page.evaluate(js_click_view)
    if not clicked_view:
        clicked_view = await _click_element_by_text(
            page, ["View Sync Code", "View sync code"], timeout_s=3.0
        )
    if not clicked_view:
        clicked_view = await _click_element_by_selector(
            page, ["#viewSyncCode", "cr-button:has-text('View')"]
        )

    if clicked_view:
        logger.info("Profile already in Sync Chain. Retrieving existing sync code...")
        await asyncio.sleep(1.5)
        code = await _extract_sync_code_from_modal(page, timeout_s=8.0)
        if code:
            await _click_element_by_text(
                page, ["OK", "Confirm", "Done", "Close"], timeout_s=2.0
            )
            await asyncio.sleep(0.5)
            await _configure_sync_preferences(
                page, sync_everything=True, custom_categories=None
            )
            return code
    else:
        # 2. Check if setup subpage needs to be opened
        await _click_element_by_selector(
            page, ["#brave-sync-setup", "cr-link-row#brave-sync-setup"]
        )
        await asyncio.sleep(1.0)

    # 2b. If the setup page shows "I have a Sync Code" (an existing chain),
    #     prefer it over starting a brand-new chain so repeated sync runs
    #     keep the same code instead of regenerating one each time.
    clicked_existing = await _click_element_by_text(
        page,
        ["I have a sync code", "I have a Sync Code", "I have a sync chain code"],
        timeout_s=3.0,
    )
    if clicked_existing:
        logger.info("Retrieving existing Sync Chain code from 'I have a Sync Code'...")
        await asyncio.sleep(1.0)
        code = await _extract_sync_code_from_modal(page, timeout_s=8.0)
        if code:
            await _click_element_by_text(
                page, ["OK", "Confirm", "Done", "Close"], timeout_s=2.0
            )
            await asyncio.sleep(0.5)
            await _configure_sync_preferences(
                page, sync_everything=True, custom_categories=None
            )
            return code

    # 3. No existing chain — start a new one
    logger.info("Initiating new Brave Sync Chain...")
    clicked_start = await _click_element_by_text(
        page,
        ["Start a new sync chain", "Start a New Sync Chain", "Start Sync Chain"],
        timeout_s=5.0,
    )
    if not clicked_start:
        await _click_element_by_selector(
            page, ["#startSyncChain", "cr-button.action-button"]
        )

    await asyncio.sleep(1.5)

    # 4. In "Choose device type" modal, click "Computer" or view code
    logger.info("Selecting device type 'Computer' to reveal 24-word sync code...")
    clicked_computer = await _click_element_by_text(
        page, ["Computer", "computer"], timeout_s=4.0
    )
    if not clicked_computer:
        await _click_element_by_selector(
            page, ["cr-button:has-text('Computer')", "#chooseComputer"]
        )

    await asyncio.sleep(1.8)

    # 4. Extract 24/25-word sync code from modal
    logger.info("Extracting 24-word Sync Chain code from dialog...")
    code = await _extract_sync_code_from_modal(page, timeout_s=10.0)
    if not code:
        # Check if there is a "Copy to clipboard" button to click first
        await _click_element_by_text(
            page, ["Copy to clipboard", "Copy code", "Copy"], timeout_s=2.0
        )
        await asyncio.sleep(0.5)
        code = await _extract_sync_code_from_modal(page, timeout_s=4.0)

    if not code:
        raise BraveAutomationError(
            "Failed to retrieve or generate 24-word Brave Sync Chain code from settings page."
        )

    logger.info("Successfully acquired Brave Sync Chain code.")

    # 5. Close/confirm modal if confirm button is present
    await _click_element_by_text(
        page, ["OK", "Confirm", "Done", "Close"], timeout_s=2.0
    )
    await asyncio.sleep(0.5)
    await _configure_sync_preferences(
        page, sync_everything=True, custom_categories=None
    )
    return code

async def _extract_sync_code_from_modal(page: Any, timeout_s: float = 8.0) -> str:
    """Extract 24/25 words from textarea.sync-code-text or dialog component."""

    start = asyncio.get_running_loop().time()

    def _validate_sync_code(text: str | None) -> str:
        if not text:
            return ""
        clean = re.sub(r"\b\d+[\.:\)]?\s*", " ", text).strip().lower()
        words = [w for w in clean.split() if w.isalpha()]
        if len(words) not in (24, 25):
            return ""
        # Only reject if it has obvious non-mnemonic navigation pollution
        if any(
            w in words for w in ("bravesoftware", "chromewebdata", "settingspageindex")
        ):
            return ""
        return " ".join(words)

    while asyncio.get_running_loop().time() - start < timeout_s:
        # 1. Primary Method: Inspect sync code dialog (.sync-code-widget or textarea.sync-code-text) across shadow roots
        try:
            js_code = """async () => {
                function findCd(root) {
                    if (!root) return null;
                    const d = root.querySelector ? root.querySelector('settings-brave-sync-code-dialog') : null;
                    if (d) return d;
                    const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
                    for (const c of all) {
                        if (c.shadowRoot) {
                            const res = findCd(c.shadowRoot);
                            if (res) return res;
                        }
                    }
                    return null;
                }
                const cd = findCd(document.body);
                if (cd && cd.syncBrowserProxy_ && typeof cd.syncBrowserProxy_.getSyncCode === 'function') {
                    try {
                        const code = await cd.syncBrowserProxy_.getSyncCode();
                        if (code && code.trim().split(/\\s+/).length >= 20) return code.trim();
                    } catch (e) {}
                }

                function findCodeInDialog(root) {
                    if (!root) return null;
                    const dlg = root.querySelector ? root.querySelector('settings-brave-sync-code-dialog, cr-dialog') : null;
                    if (dlg) {
                        const targetRoot = dlg.shadowRoot || dlg;
                        const widget = targetRoot.querySelector ? targetRoot.querySelector('.sync-code-widget') : null;
                        if (widget) {
                            const clone = widget.cloneNode(true);
                            const footer = clone.querySelector('.sync-code-footer');
                            if (footer) footer.remove();
                            const txt = (clone.innerText || clone.textContent || '').trim();
                            if (txt.split(/\\s+/).length >= 20) return txt;
                        }
                        const ta = targetRoot.querySelector ? targetRoot.querySelector('textarea.sync-code-text, textarea') : null;
                        if (ta && ta.value && ta.value.trim().split(/\\s+/).length >= 20) {
                            return ta.value.trim();
                        }
                    }
                    const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
                    for (const c of all) {
                        if (c.shadowRoot) {
                            const found = findCodeInDialog(c.shadowRoot);
                            if (found) return found;
                        }
                    }
                    return null;
                }
                return findCodeInDialog(document.body);
            }"""
            extracted_text = await page.evaluate(js_code)
            val = _validate_sync_code(extracted_text)
            if val:
                return val
        except (
            PlaywrightError,
            TimeoutError,
            RuntimeError,
            TypeError,
            AttributeError,
        ) as exc:
            logger.debug("Reading sync code from dialog raised notice", error=str(exc))

        # 2. Try clicking copy button inside dialog if present
        try:
            await _click_element_by_text(
                page, ["Copy to clipboard", "Copy code", "Copy"], timeout_s=1.0
            )
            await asyncio.sleep(0.3)
            clip = await page.evaluate(
                "navigator.clipboard ? navigator.clipboard.readText() : ''"
            )
            val = _validate_sync_code(clip)
            if val:
                return val
        except (
            PlaywrightError,
            TimeoutError,
            RuntimeError,
            TypeError,
            AttributeError,
        ) as exc:
            logger.debug("Clipboard read for sync code raised notice", error=str(exc))

        await asyncio.sleep(0.5)

    return ""

async def _get_sync_status_impl(page: Any, timeout_ms: int) -> dict[str, Any]:
    """Internal helper to inspect Brave Sync status from settings page."""
    try:
        await _navigate_to_sync_page(page, timeout_ms)
        await _wait_for_sync_ui(page, timeout_s=4.0)
    except (
        PlaywrightError,
        TimeoutError,
        RuntimeError,
        TypeError,
        AttributeError,
        BraveAutomationError,
    ) as exc:
        logger.debug(
            "Navigating for sync status inspection raised notice", error=str(exc)
        )
        return {"is_enrolled": False, "status": "unknown"}

    try:
        js_status = """async () => {
            function findElements(root, predicate) {
                let results = [];
                if (!root) return results;
                const els = root.querySelectorAll ? root.querySelectorAll('*') : [];
                for (const el of els) {
                    if (predicate(el)) results.push(el);
                    if (el.shadowRoot) {
                        results = results.concat(findElements(el.shadowRoot, predicate));
                    }
                }
                return results;
            }

            function isVisible(el) {
                if (!el) return false;
                const style = window.getComputedStyle(el);
                if (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') return false;
                const rect = el.getBoundingClientRect();
                return rect.width > 0 && rect.height > 0;
            }

            // 0. Check native sync proxy status if available
            function findProxy(root) {
                if (!root) return null;
                const els = root.querySelectorAll ? root.querySelectorAll('settings-brave-sync-page-index, settings-brave-sync-subpage, settings-brave-sync-setup, settings-brave-sync-code-dialog, settings-brave-sync-manage-devices-page') : [];
                for (const el of els) {
                    if (el.syncBrowserProxy_) return el.syncBrowserProxy_;
                }
                const all = root.querySelectorAll ? root.querySelectorAll('*') : [];
                for (const c of all) {
                    if (c.shadowRoot) {
                        const res = findProxy(c.shadowRoot);
                        if (res) return res;
                    }
                }
                return null;
            }
            const proxy = findProxy(document.body);
            if (proxy && typeof proxy.getSyncStatus === 'function') {
                try {
                    const st = await proxy.getSyncStatus();
                    if (st && st.syncSystemEnabled && !st.disabled && !st.firstSetupInProgress) {
                        return true;
                    }
                } catch (e) {}
            }

            // 1. If "Start a new sync chain" or "I have a sync code" button is visible -> NOT ENROLLED
            const setupButtons = findElements(document.body, el => {
                const tag = el.tagName.toLowerCase();
                if (tag !== 'cr-button' && tag !== 'button' && tag !== 'a') return false;
                const txt = (el.innerText || el.textContent || '').trim().toLowerCase();
                return (txt.includes('start a new sync chain') || txt.includes('i have a sync code')) && isVisible(el);
            });
            if (setupButtons.length > 0) {
                return false;
            }

            // 2. If settings-brave-sync-setup component is visible -> NOT ENROLLED
            const setupSections = findElements(document.body, el => {
                const tag = el.tagName.toLowerCase();
                return (tag === 'settings-brave-sync-setup' || el.classList.contains('sync-setup')) && isVisible(el);
            });
            if (setupSections.length > 0) {
                return false;
            }

            // 3. If "Leave sync chain", "Add new device", or "View sync code" button is visible -> ENROLLED
            const activeButtons = findElements(document.body, el => {
                const tag = el.tagName.toLowerCase();
                if (tag !== 'cr-button' && tag !== 'button' && tag !== 'a') return false;
                const txt = (el.innerText || el.textContent || '').trim().toLowerCase();
                return (txt.includes('leave sync chain') || txt.includes('view sync code') || txt.includes('add new device')) && isVisible(el);
            });
            if (activeButtons.length > 0) {
                return true;
            }

            // 4. If settings-brave-sync-configure or manage-devices-page component is visible -> ENROLLED
            const configureSections = findElements(document.body, el => {
                const tag = el.tagName.toLowerCase();
                return (tag === 'settings-brave-sync-configure' || tag === 'settings-brave-sync-manage-devices-page') && isVisible(el);
            });
            if (configureSections.length > 0) {
                return true;
            }

            return false;
        }"""
        is_enrolled = await page.evaluate(js_status)
    except (
        PlaywrightError,
        TimeoutError,
        RuntimeError,
        TypeError,
        AttributeError,
    ) as exc:
        logger.debug("Evaluating sync enrollment status raised notice", error=str(exc))
        is_enrolled = False

    return {
        "is_enrolled": bool(is_enrolled),
        "status": "active" if is_enrolled else "not_configured",
    }
