# BACKLOG — Command-Line Interface

## Progress Overview

All three FR-CLI capabilities (subcommand routing, interrupt handling, interactive wizard) are implemented; the CLI root container wires every verb — `init`, `profile`, `password`, `google`, `nr`, `browser`, `interactive` — into one aggregate entry point. No open CLI work items.

## Backlog Status

### FR-CLI-001: Route subcommands to feature handlers

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa --help` shows the full verb surface; `pytest tests/unit_cli_commands.py -q` → 27 passed at HEAD `75bc27f` (2026-12-04) |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-CLI-002: Handle interrupt signals cleanly

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | SIGINT/SIGTERM handlers registered; exit codes 130/143 with cleanup line |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

### FR-CLI-003: Provide an interactive menu mode

| Aspect | Detail |
|--------|--------|
| State | Done |
| Done | `baa interactive` runs the wizard; `pytest tests/acceptance_frd_cli_003.py` passes in the full suite (2026-12-04) |
| In Progress | None |
| Risk | None |
| Updated | 2026-12-04 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirements for the command-line interface | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Design | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
