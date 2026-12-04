# BACKLOG — Shared Foundation

## Progress Overview

All seven FR-SHARED capabilities are implemented in `modules/shared/src` and every feature module imports the shared taxonomy, contracts, and utilities. The five DT-SHARED data shapes declared in [DATA.md](DATA.md) are all in active use by the feature modules. No open shared work items.

## Backlog Status

### FR-SHARED-001: Resolve XDG Base Directories And Enforce Atomic Private I/O

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | XDG resolution + atomic private I/O utility in shared; consumed by all features; `lint-arwaky-cli scan modules` → 0 violations at HEAD `75bc27f` (2026-12-04) |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-SHARED-002: Provide Structured Observability With Sensitive Data Redaction

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | structlog-bound logger with secret redaction and rotating private file handler |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-SHARED-003: Guard Profile Mutations Against Running Browsers

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | SingletonSocket/SingletonLock running-detection probes return a bool guard |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-SHARED-004: Provide Chromium Password Cryptography And SQLite Sync

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | OSCrypt v11 encrypt/decrypt + Login Data SQLite inject/wipe; exercised by `baa password import` |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-SHARED-005: Validate And Parse Profile Credentials And CSV Files

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `profile.csv` / `passwords.csv` parsing into `ProfileCreds` with name validation |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-SHARED-006: Compute RFC 6238 TOTP Two-Factor Codes

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | 6-digit TOTP from base32 secret; TOTP unit tests pass in the full suite (262 passed, 1 skipped, 2026-12-04) |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-SHARED-007: Publish Domain Contracts And Shared Taxonomy

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Protocol/Aggregate ABCs and taxonomy VOs published; direct ABC instantiation raises `TypeError` |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirements for shared foundation | [FRD.md](FRD.md) |
| Data | Shared data shapes managed by the shared layer | [DATA.md](DATA.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
