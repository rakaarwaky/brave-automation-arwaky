# BACKLOG — Brave Profile Management

## Progress Overview

All seven FR-PROFILE capabilities (discover, import, export, reset, sync chain, rename, reconcile) are implemented and wired behind the aggregate entry point; `baa profile` exposes all eight verbs including `ensure` and `reconcile`. No open profile work items.

## Backlog Status

### FR-PROFILE-001: Discover user-data directory and list profiles

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa profile list` implemented; `pytest tests/contract_profile.py -q` → 9 passed at HEAD `75bc27f` (2026-12-04) |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-PROFILE-002: Import and provision profiles safely

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa profile ensure` / `baa profile import` implemented with running-browser guard; contract + unit tests pass (37 unit passed, 2026-12-04) |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-PROFILE-003: Export profiles to credential CSV

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa profile export` writes `profile.csv` from live Local State |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-PROFILE-004: Reset and clean up profiles

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa profile reset` implemented behind the running-browser guard |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-PROFILE-005: Automate Brave Sync Chain enrollment

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa profile sync` joins profiles to a Sync Chain; `pytest tests/unit_profile_sync.py` passes in the full suite (2026-12-04) |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-PROFILE-006: Rename existing browser profiles

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa profile rename OLD NEW [-y]` implemented with Local State + directory update |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-PROFILE-007: Reconcile profile drift across Local State, directories, and profile.csv

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa profile reconcile [--prune] [--auto-fix]` implemented; dry-run default |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirements for brave profile management | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
