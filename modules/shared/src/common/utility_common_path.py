"""Path resolution and XDG directory utilities for Brave Automation.

Stateless functions only.
"""

from __future__ import annotations

import os
import warnings
from collections.abc import Mapping
from pathlib import Path

from modules.shared.src.common.taxonomy_common_constant import APP_NAME


def get_home_path(*parts: str) -> Path:
    """Return an absolute path resolved against the user's home directory."""
    return Path.home().joinpath(*parts)


def platform_default(env_var: str) -> Path:
    """Return the spec/default base directory for env_var on Linux."""
    defaults: dict[str, Path] = {
        "XDG_DATA_HOME": get_home_path(".local", "share"),
        "XDG_STATE_HOME": get_home_path(".local", "state"),
        "XDG_CACHE_HOME": get_home_path(".cache"),
        "XDG_CONFIG_HOME": get_home_path(".config"),
    }
    return defaults.get(env_var, get_home_path(".config"))


def resolve_base_dir(
    env_var: str,
    environ: Mapping[str, str] | None = None,
    *,
    vendor: bool = True,
) -> Path:
    """Resolve one XDG base directory strictly following XDG Base Directory spec."""
    env = os.environ if environ is None else environ
    default = platform_default(env_var)

    raw = (env.get(env_var) or "").strip()
    if not raw:
        base = default
    elif Path(raw).is_absolute():
        base = Path(raw).resolve()
    else:
        warnings.warn(
            f"{env_var}={raw!r} is not an absolute path; the XDG Base "
            f"Directory Specification requires absolute paths. Ignoring "
            f"it and using {str(default)!r} instead.",
            RuntimeWarning,
            stacklevel=2,
        )
        base = default

    return base / APP_NAME if vendor else base
