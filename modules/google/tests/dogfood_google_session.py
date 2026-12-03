"""
Dogfood test: drive the real Google session storage against the local
filesystem session store (no live browser required).

Skips gracefully when the session directory cannot be created.
"""

from __future__ import annotations

from modules.google.src.capabilities_google_session import GoogleSessionStorage


class TestGoogleSessionDogfood:
    """Exercise real session-store I/O paths."""

    def test_list_sessions_on_fresh_store(self, tmp_path) -> None:
        storage = GoogleSessionStorage()
        assert storage.list_saved_sessions(session_dir=tmp_path) == []

    def test_clear_missing_session_is_noop(self, tmp_path) -> None:
        storage = GoogleSessionStorage()
        assert (
            storage.clear_session_cookies("no-such-profile", session_dir=tmp_path)
            is False
        )
