# BACKLOG — 9router Automation

## Progress Overview

The 9router feature module ships capabilities (agy / kilocode / cline), the
orchestrator, the root container, and the shared kernel in
`modules/shared/src` (the package is imported through the digit-safe
`modules.feature_9router` alias; the legacy `modules.shared.src.ninerouter`
alias now re-points at the flat shared kernel package itself). The CLI exposes
`baa nr {agy,kilocode,cline}` and the interactive 9router provider-connections
menu. Live-dashboard validation against `http://localhost:20128/dashboard/`
with a valid dashboard password remains the open item.

## Backlog Status

### FR-NR-001: Agy Provider Connection

| Aspect | Detail |
|--------|--------|
| State | In Progress |
| Done | Capability + protocol + aggregate wiring for 9router (`antigravity`); `baa nr agy` dispatches through the dashboard dialog flow |
| In Progress | Live dashboard validation, unit/contract tests against `~/.9router/db/data.sqlite` |
| Risk | Requires manual CAPTCHA/2FA intervention for some Google accounts |
| Updated | 2026-12-04 |

### FR-NR-002: Kilocode Provider Connection

| Aspect | Detail |
|--------|--------|
| State | In Progress |
| Done | Capability + protocol + aggregate wiring; `baa nr kilocode` drives device-auth |
| In Progress | Live dashboard validation, unit/contract tests |
| Risk | None |
| Updated | 2026-12-04 |

### FR-NR-003: Cline Provider Connection

| Aspect | Detail |
|--------|--------|
| State | In Progress |
| Done | Protocol + capability wired through aggregate; `baa nr cline` drives OAuth redirect |
| In Progress | Live dashboard validation, unit/contract tests |
| Risk | Requires manual CAPTCHA/2FA intervention for some Google accounts |
| Updated | 2026-12-04 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirements for 9router provider automation | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
