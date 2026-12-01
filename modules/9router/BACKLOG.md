# BACKLOG — 9router Automation

## Progress Overview

Done: 9router feature module scaffolded as a 9router clone of
`modules/omniroute` — capabilities (agy / kilocode / cline), agent, root
container, shared kernel (taxonomy / contract / utility) in
`modules/shared/src/9router` (imported via the `ninerouter` alias).
Blocked: None
Next Action: Unit/contract tests + live integration against
`http://localhost:20128/dashboard/` with a valid 9router dashboard password.

## Backlog Status

### FR-9ROUTER-001: Agy Provider Connection

| Aspect | Detail |
|--------|--------|
| State | In Progress |
| Done | Capability + protocol + aggregate wiring for 9router (`antigravity`) |
| In Progress | Unit/contract tests, live dashboard validation |
| Risk | Requires manual CAPTCHA/2FA intervention for some Google accounts |
| Updated | 2026-12-01 |

### FR-9ROUTER-002: Kilocode Provider Connection

| Aspect | Detail |
|--------|--------|
| State | In Progress |
| Done | Capability + protocol + aggregate wiring |
| In Progress | Unit/contract tests, live dashboard validation |
| Risk | None |
| Updated | 2026-12-01 |

### FR-9ROUTER-003: Cline Provider Connection

| Aspect | Detail |
|--------|--------|
| State | In Progress |
| Done | Protocol + capability wired through aggregate |
| In Progress | Unit/contract tests, live dashboard validation |
| Risk | Requires manual CAPTCHA/2FA intervention for some Google accounts |
| Updated | 2026-12-01 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirements for 9router provider automation | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
