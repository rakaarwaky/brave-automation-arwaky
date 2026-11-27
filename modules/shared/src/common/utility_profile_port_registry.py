"""Utility for managing profile-to-debugging-port mappings in XDG state.

Single-process registry: concurrent writers from multiple ``baa`` processes
can lose entries via last-writer-wins. PR-5 / multi-profile concurrent
execution may add a ``fcntl.flock`` advisory lock if needed.

The top-level import set is intentionally taxonomy-only; cross-utility
imports use ``importlib`` (AES201:FORBIDDEN_IMPORT — utility files must
not statically import other utilities).
"""

from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any

from modules.shared.src.common.taxonomy_common_constant import XDG_STATE_HOME
from modules.shared.src.common.taxonomy_common_vo import PortNumber, ProfileName

PORTS_FILE_NAME = "ports.json"


def _resolve_ports_path() -> Path:
    """Return path to ports.json under XDG_STATE_HOME."""
    return XDG_STATE_HOME / PORTS_FILE_NAME


def _load_registry_data(path: Path) -> dict[str, int]:
    """Read registry data dictionary from path or return empty dict on failure."""
    if not path.is_file():
        return {}
    try:
        raw_text = path.read_text(encoding="utf-8")
        parsed: Any = json.loads(raw_text)
        if isinstance(parsed, dict):
            return {
                str(k): int(v)
                for k, v in parsed.items()
                if isinstance(v, (int, str)) and str(v).isdigit()
            }
        return {}
    except (OSError, ValueError, TypeError):
        return {}


def write_port_entry(profile: ProfileName | str, port: PortNumber | int) -> None:
    """Write profile to port mapping in ports.json."""
    _fs = importlib.import_module("modules.shared.src.common.utility_common_fs")
    ensure_private_dir = _fs.ensure_private_dir
    write_private_text = _fs.write_private_text

    prof_key = str(profile)
    port_val = int(port)

    target_path = _resolve_ports_path()
    ensure_private_dir(target_path.parent)

    registry = _load_registry_data(target_path)
    registry[prof_key] = port_val

    serialized = json.dumps(registry, indent=2) + "\n"
    write_private_text(target_path, serialized)


def read_port_entry(profile: ProfileName | str) -> int | None:
    """Read remote debugging port for profile from ports.json, or None."""
    prof_key = str(profile)
    target_path = _resolve_ports_path()
    registry = _load_registry_data(target_path)
    return registry.get(prof_key)


def clear_port_entry(profile: ProfileName | str) -> None:
    """Remove port entry for profile from ports.json."""
    _fs = importlib.import_module("modules.shared.src.common.utility_common_fs")
    write_private_text = _fs.write_private_text

    prof_key = str(profile)
    target_path = _resolve_ports_path()
    if not target_path.is_file():
        return

    registry = _load_registry_data(target_path)
    if prof_key in registry:
        del registry[prof_key]
        serialized = json.dumps(registry, indent=2) + "\n"
        write_private_text(target_path, serialized)
