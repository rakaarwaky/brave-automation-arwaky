# BACKLOG — Browser Automation & CDP

## Progress Overview

All eight FR-BROWSER capabilities (binary resolution, dynamic port allocation, subprocess lifecycle, CDP connection, composite facade, cookie flush, browser-kind selection, multi-profile execution) are implemented and wired behind the aggregate `execute` entry point. No open browser work items.

## Backlog Status

### FR-BROWSER-001: Browser Executable Resolution

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Capability implemented; `pytest tests/contract_browser.py -q` → 8 passed at HEAD `75bc27f` (2026-12-04) |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-BROWSER-002: Dynamic Remote Debugging Port Allocation

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Capability implemented; contract tests pass at HEAD `75bc27f` (2026-12-04) |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-BROWSER-003: Subprocess Process Lifecycle Execution

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Capability implemented; contract tests pass at HEAD `75bc27f` (2026-12-04) |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-BROWSER-004: Playwright CDP Connection Management

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Capability implemented; contract tests pass at HEAD `75bc27f` (2026-12-04) |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-BROWSER-005: Composite Browser Driver Facade

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Facade wires resolver, port selector, process executor, CDP connector; `baa browser exec` exercises it (2026-12-04) |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-BROWSER-006: CDP Session Cookie Flushing

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Bounded teardown flush implemented behind `flush_cookies` |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-BROWSER-007: Browser Kind Selection

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Kind validation and resolution implemented (brave/chrome/chromium/edge) |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-BROWSER-008: Multi-Profile Browser Execution

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | Per-profile tab/navigation/pointer/keyboard/JS/CDP/screenshot/wait/attach-release primitives exposed via `baa browser exec` |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirements for browser automation & cdp | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
