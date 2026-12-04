# BACKLOG — Workspace Provisioner

## Progress Overview

All three FR-WORKSPACE capabilities (symlink/XDG provisioning, artifact provisioning, composite initialization) are implemented and exercised by `baa init`. No open workspace work items.

## Backlog Status

### FR-WORKSPACE-001: Symlink and XDG Directory Provisioning

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa init` creates `.baa/` symlinks to `$XDG_STATE_HOME/baa` and `$XDG_DATA_HOME/baa`; `pytest tests/contract_workspace.py -q` → 3 passed at HEAD `75bc27f` (2026-12-04) |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-WORKSPACE-002: Workspace Artifact Provisioning

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Template `profile.csv` and `.gitignore` rules provisioned with 0600 on private artifacts |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-WORKSPACE-003: Composite Workspace Initialization

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa init` runs symlink + artifact provisioning as one composite step |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirements for workspace provisioner | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
