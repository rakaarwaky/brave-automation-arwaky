"""Benchmark for the workspace feature (FR-WORKSPACE-001)."""

from __future__ import annotations

import time


def measure_initialize_workspace(iterations: int = 10) -> float:
    """Return the mean wall-clock seconds of one workspace provisioning."""
    from modules.workspace.src.root_workspace_container import WorkspaceContainer

    provisioner = WorkspaceContainer().provisioner
    elapsed: list[float] = []
    import tempfile
    from pathlib import Path

    for _ in range(iterations):
        with tempfile.TemporaryDirectory() as tmp:
            start = time.perf_counter()
            provisioner.initialize_workspace(Path(tmp))
            elapsed.append(time.perf_counter() - start)
    return sum(elapsed) / len(elapsed)


if __name__ == "__main__":
    print(f"mean initialize_workspace: {measure_initialize_workspace():.4f}s")
