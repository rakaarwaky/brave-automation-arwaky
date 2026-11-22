"""Browser Exec Orchestrator Agent (FR-BAA-009).

Coordinates multi-profile browser execution via IBrowserExecAggregate.
Holds a per-profile lock map in __init__ to serialize calls per profile
while keeping profiles parallel.
"""

from __future__ import annotations

import threading

from modules.shared.src.browser.contract_browser_aggregate import (
    IBrowserExecAggregate,
)
from modules.shared.src.browser.contract_browser_protocol import (
    IBrowserConnectorProtocol,
    IBrowserExecProtocol,
)
from modules.shared.src.common.taxonomy_common_error import BraveBrowserError
from modules.shared.src.common.taxonomy_common_vo import (
    BrowserExecOp,
    BrowserExecRequest,
    BrowserExecResponse,
    ProfileName,
)


# ─── Block 1: Module Declaration ─────────────────────────
class BrowserExecOrchestrator(IBrowserExecAggregate):
    """Orchestrator coordinating multi-profile browser execution primitives.

    Page ownership is delegated to ``exec_capability``; the orchestrator does
    not keep a second, unsynchronized page registry. ``bind_page`` /
    ``release_page`` / ``get_page`` forward to the capability so callers can
    bind via either the orchestrator or the capability with the same effect.
    """

    def __init__(
        self,
        exec_capability: IBrowserExecProtocol,
        connector: IBrowserConnectorProtocol | None = None,
    ) -> None:
        self._exec = exec_capability
        # ``connector`` is retained for forward-compat with PR-6's CDP attach-only
        # flow where the orchestrator needs to attach to an already-running
        # browser by port without spawning a new process. Not used by
        # ``execute()`` today.
        self._connector = connector
        self._locks: dict[str, _ProfileLock] = {}

    # ─── Block 2: Module Contract ─────────────────────────
    def execute(self, request: BrowserExecRequest) -> BrowserExecResponse:
        """Execute a single browser_exec primitive on the request's profile.

        Any exception raised by the capability (including Playwright-side
        failures) is captured and returned as
        ``BrowserExecResponse(ok=False, error=...)`` so callers always see
        the response envelope.
        """
        profile = str(request.profile)

        lock = self._get_lock(profile)

        try:
            with lock:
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
        Returns the capability's ``page_info`` dict (url / title / width /
        height) as a stable view of the bound page; the raw Playwright
        ``Page`` handle is owned by the capability per AES201 and is not
        exposed through the aggregate protocol. Callers that need to drive
        the page directly should bind via ``BrowserExecCapability.bind_page``.
        """
        key = str(profile)
        if not self._exec.has_page(key):
            raise BraveBrowserError(
                f"No active browser session for profile {key!r}; "
                "call bind_page(profile, page) before invoking "
                "browser_exec primitives."
            )
        return self._exec.page_info(key)

    def get_page_for_profile(self, profile: ProfileName | str) -> object:
        """Cross-feature entry: return a summary of the profile's session."""
        return self.get_page(profile)

    # ─── Block 3: Module Helpers ─────────────────────────
    def bind_page(self, profile: ProfileName | str, page: object) -> None:
        """Register an active Page handle for a profile's session."""
        self._exec.bind_page(profile, page)

    def release_page(self, profile: ProfileName | str) -> None:
        """Remove the Page handle for a profile's session."""
        self._exec.release_page(profile)

    def __repr__(self) -> str:
        return "BrowserExecOrchestrator()"

    def _get_lock(self, profile: str) -> _ProfileLock:
        """Return or create the threading lock for a profile."""
        lock = self._locks.get(profile)
        if lock is None:
            lock = _ProfileLock()
            self._locks.update({profile: lock})
        return lock

    def _dispatch(self, request: BrowserExecRequest, profile: str) -> object:
        """Dispatch a request to the bound capability and profile handle."""
        op: BrowserExecOp = request.op
        cap = self._exec

        if not cap.has_page(profile):
            raise BraveBrowserError(
                f"No active browser session for profile {profile!r}; "
                "call bind_page(profile, page) before invoking "
                "browser_exec primitives."
            )

        if op == "new_tab":
            return cap.new_tab(profile, request.url or "about:blank")
        if op == "goto_url":
            return cap.goto_url(profile, request.url or "about:blank")
        if op == "page_info":
            return cap.page_info(profile)
        if op == "click_at_xy":
            if request.x is None or request.y is None:
                raise BraveBrowserError("click_at_xy requires x and y.")
            return cap.click_at_xy(profile, request.x, request.y)
        if op == "type_text":
            return cap.type_text(profile, request.text or "")
        if op == "js":
            return cap.js(profile, request.code or "")
        if op == "cdp":
            if not request.method:
                raise BraveBrowserError("cdp requires a method.")
            return cap.cdp(profile, request.method, request.params)
        if op == "wait_for_load":
            return cap.wait_for_load(profile)
        if op == "list_tabs":
            return cap.list_tabs(profile)
        if op == "screenshot":
            return cap.screenshot(profile, request.full_page)
        raise BraveBrowserError(f"Unknown browser exec op: {op!r}")


class _ProfileLock:
    """Wrapper around threading.Lock providing context manager support."""

    def __init__(self) -> None:
        self._lock = threading.Lock()

    def __enter__(self) -> None:
        self._lock.acquire()

    def __exit__(self, exc_type: object, exc_val: object, exc_tb: object) -> None:
        self._lock.release()
