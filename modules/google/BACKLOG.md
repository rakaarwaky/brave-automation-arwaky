# BACKLOG — Google Automation

## Progress Overview

All three FR-GOOGLE capabilities (login, logout, session storage) are implemented and exposed through `baa google {login,logout,session list|clear}`. No open Google work items.

## Backlog Status

### FR-GOOGLE-001: Google Login Automation

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa google login` implements TOTP-aware login with challenge polling; `pytest tests/contract_google.py -q` → 5 passed at HEAD `75bc27f` (2026-12-04) |
| In Progress | None |
| Risk | Manual CAPTCHA/2FA intervention still required for accounts that serve a challenge |
| Updated | 2026-12-04 |

### FR-GOOGLE-002: Google Logout Automation

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa google logout` signs out and purges session cookies |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-GOOGLE-003: Google Session Storage

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa google session list|clear` persists/retrieves/clears session cookies under `$XDG_DATA_HOME/baa/session/<profile>/` |
| In Progress | None |
| Risk | One unit test (`unit_google_automation.py`) skips by design when no live Google session is available (2026-12-04) |
| Updated | 2026-12-04 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirements for google automation | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
