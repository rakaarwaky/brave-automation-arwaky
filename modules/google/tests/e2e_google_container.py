"""
End-to-end lifecycle test: build the container, resolve the aggregate, and
drive a no-op aggregate operation through the full request/response cycle.
"""

from __future__ import annotations

from modules.google.src.root_google_container import GoogleContainer

from modules.shared.src.common.taxonomy_common_vo import GoogleRequest, GoogleResponse


class TestGoogleE2ELifecycle:
    """Full request lifecycle through the aggregate entry point."""

    def test_request_response_lifecycle(self) -> None:
        container = GoogleContainer(browser_aggregate=None)
        response = container.orchestrator.execute(
            GoogleRequest(op="list_sessions")
        )
        assert isinstance(response, GoogleResponse)
        assert response.op == "list_sessions"
        assert response.ok is True
        assert response.payload is not None
