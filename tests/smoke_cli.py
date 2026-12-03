"""
Smoke tests for Brave Automation CLI (baa).
Ensures the CLI application boots, parses arguments, and responds in under 5 seconds.
"""

from __future__ import annotations

import time
from unittest.mock import patch

import pytest

from modules.cli import main


class TestCliSmoke:
    """Smoke test suite verifying fast boot and responsive CLI execution."""

    def test_smoke_cli_help(self, capsys: pytest.CaptureFixture[str]) -> None:
        start = time.perf_counter()
        with patch("sys.argv", ["baa", "--help"]):
            with pytest.raises(SystemExit) as exc:
                main()
            assert exc.value.code == 0

        duration = time.perf_counter() - start
        captured = capsys.readouterr()
        assert "usage: baa" in captured.out
        assert duration < 2.0

    def test_smoke_cli_version(self, capsys: pytest.CaptureFixture[str]) -> None:
        start = time.perf_counter()
        with patch("sys.argv", ["baa", "--version"]):
            with pytest.raises(SystemExit) as exc:
                main()
            assert exc.value.code == 0

        duration = time.perf_counter() - start
        captured = capsys.readouterr()
        assert "baa" in captured.out
        assert duration < 2.0

    def test_smoke_cli_no_args_shows_help(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        start = time.perf_counter()
        with patch("sys.argv", ["baa"]):
            main()

        duration = time.perf_counter() - start
        captured = capsys.readouterr()
        assert "usage: baa" in captured.out
        assert duration < 2.0

    def test_smoke_cli_interactive_instant_exit(self) -> None:
        start = time.perf_counter()
        with (
            patch("sys.argv", ["baa", "interactive"]),
            patch("builtins.input", return_value="0"),
        ):
            main()

        duration = time.perf_counter() - start
        assert duration < 2.0
