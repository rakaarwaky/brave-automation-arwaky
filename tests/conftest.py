"""
Pytest configuration and sandbox environment setup.
Enforces XDG isolation BEFORE any application module is imported.
"""
from __future__ import annotations

import os
import shutil
import tempfile
from collections.abc import Generator
from pathlib import Path

# Set up isolated XDG and Browser sandbox directory before importing modules
_SANDBOX_DIR = Path(tempfile.mkdtemp(prefix="baa_test_sandbox_")).resolve()
_MOCK_BRAVE_DIR = _SANDBOX_DIR / "mock_brave_user_data"
_MOCK_BRAVE_DIR.mkdir(parents=True, exist_ok=True)
(_MOCK_BRAVE_DIR / "Default").mkdir(parents=True, exist_ok=True)
(_MOCK_BRAVE_DIR / "Local State").write_text(
    '{"profile":{"info_cache":{"Default":{"name":"Default"}}}}', encoding="utf-8"
)

os.environ["XDG_DATA_HOME"] = str(_SANDBOX_DIR / "data")
os.environ["XDG_STATE_HOME"] = str(_SANDBOX_DIR / "state")
os.environ["XDG_CONFIG_HOME"] = str(_SANDBOX_DIR / "config")
os.environ["XDG_CACHE_HOME"] = str(_SANDBOX_DIR / "cache")
os.environ["BAA_NO_FILE_LOG"] = "1"
os.environ["BAA_BRAVE_USER_DATA_DIR"] = str(_MOCK_BRAVE_DIR)
os.environ["BAA_USER_DATA_DIR"] = str(_MOCK_BRAVE_DIR)

import pytest


@pytest.fixture(scope="session", autouse=True)
def clean_sandbox() -> Generator[None, None, None]:
    """Ensure sandbox directory exists during test session and cleanup on exit."""
    (_SANDBOX_DIR / "data").mkdir(parents=True, exist_ok=True)
    (_SANDBOX_DIR / "state").mkdir(parents=True, exist_ok=True)
    (_SANDBOX_DIR / "config").mkdir(parents=True, exist_ok=True)
    (_SANDBOX_DIR / "cache").mkdir(parents=True, exist_ok=True)
    try:
        yield
    finally:
        shutil.rmtree(_SANDBOX_DIR, ignore_errors=True)


@pytest.fixture
def tmp_dir(tmp_path: Path) -> Path:
    """Convenience fixture returning a dedicated temporary Path for each test."""
    return tmp_path
