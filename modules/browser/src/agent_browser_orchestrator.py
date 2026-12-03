"""Browser Feature Orchestrator Agent.

Single orchestrator class (BrowserOrchestrator) behind the single browser
aggregate (IBrowserAggregate). Coordinates binary resolution, port
allocation, process lifecycle execution, CDP connection, and multi-profile
browser execution primitives via an injected IBrowserExecProtocol capability.

Orchestration only: coordinates capabilities without direct I/O.
"""

from __future__ import annotations

import asyncio
import contextlib
import threading
import time
from collections.abc import AsyncIterator, Mapping
from contextlib import AbstractAsyncContextManager
from typing import Any

from modules.browser.src.contract_browser_aggregate import IBrowserAggregate
from modules.browser.src.contract_browser_exec_aggregate import (
    IBrowserExecOrchestrator,
)
from modules.shared.src.taxonomy_common_error import BraveBrowserError
from modules.shared.src.taxonomy_common_vo import (
    BrowserExecOp,
    BrowserExecRequest,
    BrowserExecResponse,
    BrowserKind,
    PortNumber,
    ProfileName,
)

from .contract_browser_protocol import (
    IBrowserConnectorProtocol,
    IBrowserExecProtocol,
    IBrowserKindSelectorProtocol,
    IBrowserLifecycleProtocol,
    IBrowserResolverProtocol,
    IBrowserSelectorProtocol,
    IBrowserSessionFlushProtocol,
)
from .utility_profile_port_registry import (
    clear_port_entry,
    read_port_entry,
    write_port_entry,
)


# ─── Block 1: Module Declaration ─────────────────────────────
class BrowserOrchestrator(IBrowserAggregate, IBrowserExecOrchestrator):
    """Single browser orchestrator: lifecycle, CDP, and exec primitives.

    Implements ``IBrowserAggregate`` (async launch/connect/teardown via
    ``execute``) and exposes the multi-profile browser exec primitives
    (new_tab, goto_url, page_info, click_at_xy, type_text, js, cdp,
    wait_for_load, list_tabs, screenshot) plus session page binding
    (bind_page / release_page / get_page / bind_connection / has_page)
    through an injected ``IBrowserExecProtocol`` capability.

    Page ownership is delegated to ``exec_capability``; the orchestrator does
    not keep a second, unsynchronized page registry. A per-profile lock map
    serializes calls per profile while keeping profiles parallel.
    """

    # Seconds to wait after CDP disconnect before terminating browser process,
    # giving Chromium time to flush injected cookies to the profile SQLite DB.
    _COOKIE_FLUSH_WAIT_SECONDS: float = 1.5

    def __init__(
        self,
        resolver: IBrowserResolverProtocol,
        selector: IBrowserSelectorProtocol,
        executor: IBrowserLifecycleProtocol,
        connector: IBrowserConnectorProtocol,
        session_flusher: IBrowserSessionFlushProtocol | None = None,
        kind_selector: IBrowserKindSelectorProtocol | None = None,
        exec_capability: IBrowserExecProtocol | None = None,
    ) -> None:
        self._resolver = resolver
        self._selector = selector
        self._executor = executor
        self._connector = connector
        self._session_flusher = session_flusher
        self._kind_selector = kind_selector
        self._exec = exec_capability
        self._locks: dict[str, _ProfileLock] = {}

    # ─── Block 2: Module Contract ────────────────────────────
    def execute(
        self,
        profile: ProfileName | str | None = None,
        headless: bool = False,
        browser_type: BrowserKind | str = "brave",
        attach_only: bool = False,
        cdp_port: PortNumber | None = None,
    ) -> AbstractAsyncContextManager[Any]:
        """Single entry point: launches browser, connects CDP, yields Page, and ensures teardown.

        When ``attach_only`` is True, skips launching a browser process and
        instead connects CDP to an already-running browser on ``cdp_port``
        (or a port resolved from the profile's port-registry entry). Teardown
        only disconnects CDP — it does not terminate a process we did not
        spawn.
        """
        return self._create_session_context(
            profile=profile,
            headless=headless,
            browser_type=browser_type,
            attach_only=attach_only,
            cdp_port=cdp_port,
        )

    def execute_exec_request(self, request: BrowserExecRequest) -> BrowserExecResponse:
        """Execute a single browser_exec primitive on the request's profile.

        Any exception raised by the capability is captured and returned as
        ``BrowserExecResponse(ok=False, error=...)``.

        When ``request.attach_only`` is True and the profile has no page bound
        yet, the orchestrator first connects CDP to an already-running browser
        on ``request.cdp_port`` (or the profile's port-registry entry), binds
        the resulting Page to the capability, and then dispatches the op.
        """
        if self._exec is None:
            raise BraveBrowserError(
                "No browser execution capability wired into BrowserOrchestrator"
            )
        profile = str(request.profile)

        lock = self._get_lock(profile)

        try:
            with lock:
                self._maybe_attach_only(request, profile)
                payload = self._dispatch(request, profile)
            return BrowserExecResponse(
                op=request.op,
                profile=profile,
                ok=True,
                payload=payload,
            )
        except BraveBrowserError as exc:
            return BrowserExecResponse(
                op=request.op,
                profile=profile,
                ok=False,
                payload=None,
                error=str(exc),
            )

    def get_page(self, profile: ProfileName | str) -> object:
        """Return a read-only summary of the profile's active browser session.

        Raises ``BraveBrowserError`` when no Page is bound for the profile.
        """
        if self._exec is None or not self._exec.has_page(profile):
            raise BraveBrowserError(
                f"No active browser session for profile {profile!r}; "
                "call bind_page(profile, page) before invoking "
                "browser_exec primitives."
            )
        return self._exec.page_info(profile)

    def get_page_for_profile(self, profile: ProfileName | str) -> object:
        """Cross-feature entry: return a summary of the profile's session."""
        return self.get_page(profile)

    def bind_page(self, profile: ProfileName | str, page: object) -> None:
        """Register an active Page handle for a profile's session."""
        if self._exec is None:
            raise BraveBrowserError(
                "No browser execution capability wired into BrowserOrchestrator"
            )
        self._exec.bind_page(profile, page)

    def bind_connection(self, profile: ProfileName | str, conn: object) -> None:
        """Register a CDP connection for a profile's attach-only session."""
        if self._exec is None:
            raise BraveBrowserError(
                "No browser execution capability wired into BrowserOrchestrator"
            )
        self._exec.bind_connection(profile, conn)

    def release_page(self, profile: ProfileName | str) -> None:
        """Remove the Page handle for a profile's session."""
        if self._exec is None:
            raise BraveBrowserError(
                "No browser execution capability wired into BrowserOrchestrator"
            )
        self._exec.release_page(profile)

    def has_page(self, profile: ProfileName | str) -> bool:
        """Return True if a Page handle is bound for the profile's session."""
        if self._exec is None:
            return False
        return self._exec.has_page(profile)

    def new_tab(self, profile: ProfileName | str, url: str) -> dict[str, Any]:
        """Open a new tab in the profile's browser and navigate to url."""
        self._require_page(profile)
        return self._exec.new_tab(profile, url)

    def goto_url(self, profile: ProfileName | str, url: str) -> dict[str, Any]:
        """Navigate the current tab of the profile's browser to url."""
        self._require_page(profile)
        return self._exec.goto_url(profile, url)

    def page_info(self, profile: ProfileName | str) -> dict[str, Any]:
        """Return current page info: url, title, width, height, etc."""
        self._require_page(profile)
        return self._exec.page_info(profile)

    def click_at_xy(self, profile: ProfileName | str, x: int, y: int) -> dict[str, Any]:
        """Click at screen coordinates in the profile's browser."""
        self._require_page(profile)
        return self._exec.click_at_xy(profile, x, y)

    def type_text(self, profile: ProfileName | str, text: str) -> dict[str, Any]:
        """Type text into the focused element of the profile's browser."""
        self._require_page(profile)
        return self._exec.type_text(profile, text)

    def js(self, profile: ProfileName | str, code: str) -> dict[str, Any]:
        """Run JavaScript in the profile's current page."""
        self._require_page(profile)
        return self._exec.js(profile, code)

    def cdp(
        self,
        profile: ProfileName | str,
        method: str,
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Send a raw Chrome DevTools Protocol command."""
        self._require_page(profile)
        return self._exec.cdp(profile, method, params)

    def wait_for_load(self, profile: ProfileName | str) -> dict[str, Any]:
        """Wait for the profile's current page to finish loading."""
        self._require_page(profile)
        return self._exec.wait_for_load(profile)

    def list_tabs(self, profile: ProfileName | str) -> dict[str, Any]:
        """List all open tabs in the profile's browser."""
        self._require_page(profile)
        return self._exec.list_tabs(profile)

    def screenshot(
        self, profile: ProfileName | str, full_page: bool = True
    ) -> dict[str, Any]:
        """Capture a screenshot of the profile's current browser view."""
        self._require_page(profile)
        return self._exec.screenshot(profile, full_page)

    # ─── Block 3: Module Helpers ─────────────────────────────
    @contextlib.asynccontextmanager
    async def _create_session_context(
        self,
        profile: ProfileName | str | None = None,
        headless: bool = False,
        browser_type: BrowserKind | str = "brave",
        attach_only: bool = False,
        cdp_port: PortNumber | None = None,
    ) -> AsyncIterator[Any]:
        """Context manager orchestrating full process launch, CDP attach, and teardown."""
        if attach_only:
            async with self._attach_only_context(
                profile=profile, cdp_port=cdp_port
            ) as page:
                yield page
            return

        kind = (
            self._kind_selector.select_browser_kind(browser_type)
            if self._kind_selector is not None
            else self._normalize_kind(browser_type)
        )
        bin_path, prefix_args = self._resolver.resolve_binary(kind)
        last_error: Exception | None = None
        for _attempt in range(2):
            port = self._selector.select_free_port()
            proc = self._executor.execute_process(
                binary=bin_path,
                args=prefix_args,
                port=port,
                profile=profile,
                headless=headless,
            )
            conn = self._connector.connect_cdp(port)
            try:
                page = await conn.__aenter__()
            except (
                BraveBrowserError,
                OSError,
                ConnectionError,
                RuntimeError,
                TimeoutError,
            ) as exc:
                self._executor.terminate_process(proc)
                last_error = exc
                continue

            if profile is not None:
                write_port_entry(profile, port)
            try:
                yield page
            finally:
                if profile is not None:
                    clear_port_entry(profile)
                await conn.__aexit__(None, None, None)
                self._flush_cookies_blocking(proc)
                self._executor.terminate_process(proc)
            return

        raise BraveBrowserError(
            f"Browser session failed after retries: {last_error}"
        ) from last_error

    @contextlib.asynccontextmanager
    async def _attach_only_context(
        self,
        profile: ProfileName | str | None = None,
        cdp_port: PortNumber | int | None = None,
    ) -> AsyncIterator[Any]:
        """Connect CDP to an already-running browser without spawning a process.

        Resolves the port from ``cdp_port`` or the profile's port-registry
        entry. On teardown only disconnects CDP; the external process owns its
        lifecycle and the port registry entry is left intact.
        """
        port: int | None
        if cdp_port is not None:
            port = int(cdp_port)
        elif profile is not None:
            port = read_port_entry(profile)
        else:
            port = None

        if port is None:
            raise BraveBrowserError(
                "attach_only requires a resolvable CDP port "
                "(pass cdp_port or ensure the profile has a port registry entry)"
            )

        conn = self._connector.connect_cdp(PortNumber(port))
        page = await conn.__aenter__()
        try:
            yield page
        finally:
            await conn.__aexit__(None, None, None)

    @staticmethod
    def _normalize_kind(browser_type: BrowserKind | str) -> BrowserKind:
        """Fallback validation when no dedicated kind selector is wired in."""
        from typing import cast

        kind = str(browser_type).strip().lower()
        if kind in {"brave", "chrome", "chromium", "edge"}:
            return cast(BrowserKind, kind)
        raise BraveBrowserError(f"Unknown browser kind {kind!r}")

    def _flush_cookies_blocking(self, proc: object) -> None:
        """Hold teardown so Chromium flushes injected session cookies to SQLite."""
        if self._session_flusher is not None:
            self._session_flusher.flush_cookies(proc)
            return
        time.sleep(self._COOKIE_FLUSH_WAIT_SECONDS)

    def _get_lock(self, profile: str) -> _ProfileLock:
        """Return or create the threading lock for a profile."""
        lock = self._locks.get(profile)
        if lock is None:
            lock = _ProfileLock()
            self._locks.update({profile: lock})
        return lock

    def _maybe_attach_only(self, request: BrowserExecRequest, profile: str) -> None:
        """Connect CDP and bind a Page when attach_only is set and no page is bound."""
        if (
            not request.attach_only
            or self._exec is None
            or self._exec.has_page(profile)
        ):
            return
        if self._connector is None:
            raise BraveBrowserError(
                "attach_only requires a browser connector; none injected into "
                "BrowserOrchestrator"
            )
        port: int | None
        if request.cdp_port is not None:
            port = int(request.cdp_port)
        else:
            port = read_port_entry(profile)
        if port is None:
            raise BraveBrowserError(
                "attach_only requires a resolvable CDP port "
                "(pass cdp_port or ensure the profile has a port registry entry)"
            )
        conn = self._connector.connect_cdp(PortNumber(port))
        page = asyncio.run(conn.__aenter__())
        try:
            self._exec.bind_page(profile, page)
            self._exec.bind_connection(profile, conn)
        except BraveBrowserError:
            asyncio.run(conn.__aexit__(None, None, None))
            raise

    def _dispatch(self, request: BrowserExecRequest, profile: str) -> object:
        """Dispatch a request to the bound capability and profile handle."""
        if self._exec is None:
            raise BraveBrowserError(
                "No browser execution capability wired into BrowserOrchestrator"
            )
        op: BrowserExecOp = request.op
        cap = self._exec

        if not cap.has_page(profile):
            raise BraveBrowserError(
                f"No active browser session for profile {profile!r}; "
                "call bind_page(profile, page) before invoking "
                "browser_exec primitives."
            )

        if op == "click_at_xy":
            if request.x is None or request.y is None:
                raise BraveBrowserError("click_at_xy requires x and y.")
            return cap.click_at_xy(profile, request.x, request.y)
        if op == "cdp":
            if not request.method:
                raise BraveBrowserError("cdp requires a method.")
            return cap.cdp(profile, request.method, request.params)

        table = {
            "new_tab": lambda: cap.new_tab(profile, request.url or "about:blank"),
            "goto_url": lambda: cap.goto_url(profile, request.url or "about:blank"),
            "page_info": lambda: cap.page_info(profile),
            "type_text": lambda: cap.type_text(profile, request.text or ""),
            "js": lambda: cap.js(profile, request.code or ""),
            "wait_for_load": lambda: cap.wait_for_load(profile),
            "list_tabs": lambda: cap.list_tabs(profile),
            "screenshot": lambda: cap.screenshot(profile, request.full_page),
        }
        handler = table.get(op)
        if handler is None:
            raise BraveBrowserError(f"Unknown browser exec op: {op!r}")
        return handler()

    def _require_page(self, profile: ProfileName | str) -> None:
        """Ensure a Page is bound for the profile; raise outside a session."""
        key = str(profile)
        if self._exec is None or not self._exec.has_page(key):
            raise BraveBrowserError(
                f"No active browser session for profile {key!r}; "
                "call bind_page(profile, page) before invoking "
                "browser_exec primitives."
            )

    def __repr__(self) -> str:
        return "BrowserOrchestrator()"


class _ProfileLock:
    """Wrapper around threading.Lock providing context manager support."""

    def __init__(self) -> None:
        self._lock = threading.Lock()

    def __enter__(self) -> None:
        self._lock.acquire()

    def __exit__(self, exc_type: object, exc_val: object, exc_tb: object) -> None:
        self._lock.release()
