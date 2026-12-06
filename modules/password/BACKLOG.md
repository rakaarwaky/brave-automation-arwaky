# BACKLOG — Native Password Manager

## Progress Overview

All four FR-PASSWORD capabilities (list, import & profile synchronization, export, reset) are implemented and exposed through `baa password {list,generate,export,import,reset}`. No open password work items.

## Backlog Status

### FR-PASSWORD-001: Password Credential Listing

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa password list` parses `passwords.csv`; `pytest tests/contract_password.py -q` → 9 passed at HEAD `75bc27f` (2026-12-04) |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-PASSWORD-002: Chromium Password CSV Import & Profile Synchronization

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa password import` encrypts via OSCrypt v11 and injects into per-profile `Login Data` DBs; 19 unit tests pass (2026-12-04) |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-PASSWORD-003: Chromium Password CSV Export

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa password generate` / `baa password export` produce consolidated and per-profile CSVs with 0600 permissions |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-PASSWORD-004: Browser Password Reset

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa password reset` wipes all saved credentials across Brave profiles' SQLite `Login Data` databases |
| In Progress | None |
| Risk | Destructive verb; guarded by `--yes` confirmation flag |
| Updated | 2026-12-04 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirements for native password manager | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
