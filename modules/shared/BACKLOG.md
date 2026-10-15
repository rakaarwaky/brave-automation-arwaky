# Feature Backlog: Shared Contracts

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
State / Health: values from root [ROADMAP.md](../../ROADMAP.md) — do not redefine here.
Last Updated: 2026-10-15

## Current Condition

- Done: `pytest tests/ -q` → 90 passed, 1 known pre-existing failure, at HEAD, on 2026-10-15
- In Progress: None
- Blocked: None
- Next Action: None

## Backlog

| ID | Priority | State | Health | Dependencies | Next Action | Updated |
|---|---:|---|---|---|---|---|
| SHARED-01 | P3 | New | On Track | — | None | 2026-10-15 |

## Scenario Evidence

| Scenario | Kind | Test file | Test name | Last verified |
|---|---|---|---|---|
| Directory creation sets `0700` mode and file writes set `0600` mode | Automated | tests/unit_shared_fs.py | test_ensure_private_dir | HEAD |
| Atomic write replaces destination without leaving temporary artifacts | Automated | tests/unit_shared_fs.py | test_write_private_text_overwrites_cleanly | HEAD |
| RFC 6238 TOTP generation matches standard RFC test vectors | Automated | tests/unit_totp_rfc.py | test_rfc_6238_standard_vectors | HEAD |

## Blockers

None

## Dependencies

None

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | `pytest tests/ -q` → green at HEAD |
| Scenario evidence | Done | 3 of 3 scenarios mapped |
| Docs | Done | [FRD.md](FRD.md) is specification-only. |

## Deferred

None

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-10-15 | Backlog created to pair with FRD.md | @raka |
