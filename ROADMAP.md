# ROADMAP — Brave Automation Arwaky

## Progress Overview

Seven of eight project requirements are Done and shipping: browser process/CDP, the CLI command surface, Google session automation, password storage, profile lifecycle, and the shared foundation + workspace. One entry — 9router provider automation — is In Progress, pending live-dashboard validation.

## Roadmap Status

### PR-BAA-001: Browser Module

| Aspect | Detail |
|---|---|
| Priority | P0 |
| State | Done |
| Backlog | [BACKLOG.md](modules/browser/BACKLOG.md) |
| Updated | 2026-11-16 |

### PR-BAA-002: CLI Command Surface

| Aspect | Detail |
|---|---|
| Priority | P1 |
| State | Done |
| Backlog | [BACKLOG.md](modules/cli/BACKLOG.md) |
| Updated | 2026-11-16 |

### PR-BAA-003: Google Session Automation

| Aspect | Detail |
|---|---|
| Priority | P2 |
| State | Done |
| Backlog | [BACKLOG.md](modules/google/BACKLOG.md) |
| Updated | 2026-11-16 |

### PR-BAA-008: 9router Provider Automation

| Aspect | Detail |
|---|---|
| Priority | P2 |
| State | In Progress |
| Backlog | [BACKLOG.md](modules/9router/BACKLOG.md) |
| Updated | 2026-12-04 |

### PR-BAA-005: Password Storage Management

| Aspect | Detail |
|---|---|
| Priority | P1 |
| State | Done |
| Backlog | [BACKLOG.md](modules/password/BACKLOG.md) |
| Updated | 2026-11-16 |

### PR-BAA-006: Profile Lifecycle Management

| Aspect | Detail |
|---|---|
| Priority | P0 |
| State | Done |
| Backlog | [BACKLOG.md](modules/profile/BACKLOG.md) |
| Updated | 2026-11-16 |

### PR-BAA-007: Shared Foundation and Workspace Module

| Aspect | Detail |
|---|---|
| Priority | P2 |
| State | Done |
| Backlog | [BACKLOG.md](modules/shared/BACKLOG.md) |
| Updated | 2026-11-16 |

## Reference

| Artifact | Purpose | Link |
|---|---|---|
| PRD | Business goals, user stories, and scope | [PRD.md](PRD.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](ARCHITECTURE.md) |
## Status — current state

What is true now (as of 2026-12-04, at HEAD `75bc27f`), with evidence:

- Seven of eight PR-BAA entries are Done: browser, CLI, Google, password, profile, and shared/workspace features all ship with passing contract + unit tests (full suite 262 passed, 1 skipped).
- PR-BAA-008 (9router) is In Progress: capabilities are implemented and `baa nr` dispatches, but live-dashboard validation against `http://localhost:20128/dashboard/` is still open.
