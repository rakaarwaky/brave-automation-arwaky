# FRD — Command-Line Interface
## Feature Overview
The CLI module is the primary user-facing orchestrator for `baa`. It parses
command-line arguments and interactive menu selections, then dispatches each
request to the underlying feature aggregates (`profile`, `password`, `google`,

## Functional Requirements

### FR-CLI-001: Route subcommands to feature handlers

**Description:** This capability provides route subcommands to feature handlers for the command-line interface feature.

#### Business Logic
- The capability executes its core route subcommands to feature handlers logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | Parsed argument namespace |
| **Output** | Structured log output; every handler returns void |
| **Protocol** | CLI argument parser and command surface dispatch |
| **Method** | parse_args() → dispatch to command handler |
| **Event** | cli.route.invoked |
| **Error** | `BraveAutomationError` on handler failure; `ConfigurationError` on validation failure. |

#### Test
| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Capability is initialized | The caller invokes the primary method | The expected output type is returned and the domain event is logged |
| An error condition is triggered | The caller invokes the method with invalid input | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Success Rate | 99.9% |
| p95 Latency | < 2s |

### FR-CLI-002: Handle interrupt signals cleanly

**Description:** This capability provides handle interrupt signals cleanly for the command-line interface feature.

#### Business Logic
- The capability executes its core handle interrupt signals cleanly logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | Process signals intercepted by registered handlers |
| **Output** | Cleanup line on stderr; exit code 130/143 |
| **Protocol** | signal.signal(signal.SIGINT/SIGTERM, handler) |
| **Method** | handle_sigint(signum, frame) → sys.exit(130/143) |
| **Event** | cli.interrupt.handled |
| **Error** | Hook exceptions are swallowed; the process always exits with the signal-appropriate code. |

#### Test
| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Capability is initialized | The caller invokes the primary method | The expected output type is returned and the domain event is logged |
| An error condition is triggered | The caller invokes the method with invalid input | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Success Rate | 99.9% |
| p95 Latency | < 2s |

### FR-CLI-003: Provide an interactive menu mode

**Description:** This capability provides provide an interactive menu mode for the command-line interface feature.

#### Business Logic
- The capability executes its core provide an interactive menu mode logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | User numeric menu selections plus prompted values |
| **Output** | Same command handler output as the parser path |
| **Protocol** | cmd_interactive(args) → run_interactive_wizard(surface) |
| **Method** | Input |
| **Event** | cli.interactive.invoked |
| **Error** | Handler errors surface as `BraveAutomationError` subclasses after being logged. |

#### Test
| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Capability is initialized | The caller invokes the primary method | The expected output type is returned and the domain event is logged |
| An error condition is triggered | The caller invokes the method with invalid input | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Success Rate | 99.9% |
| p95 Latency | < 2s |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | Command-LineInterfaceOrchestrator |
| Aggregate | ICommand-LineInterfaceAggregate.execute |
| Method | execute |
| Request | Command-LineInterfaceRequest |
| Response | Command-LineInterfaceResponse |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| Backlog | Task tracking for the command-line interface feature | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |

## Status — current state

What is true now (as of 2026-12-04, at HEAD `75bc27f`), with evidence:

- All three FR-CLI capabilities are implemented in `modules/cli/src`; the CLI exposes `baa {interactive,init,profile,password,google,nr,browser}` plus `--version` and `--list` flags (`baa --help`).
- Evidence: CLI routing and interactive-mode tests pass in the full suite (262 passed, 1 skipped, 2026-12-04).
