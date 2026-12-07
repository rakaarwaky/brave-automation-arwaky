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

**Description:** This capability opens a TTY-only interactive wizard that lets the caller
walk every feature area (profile, password, google, workspace, and 9router provider
connections) without typing the full `baa` subcommand. The main menu routes
`Profile Management` to option 1, `Password Management` to option 2, `Google
Automation` to option 3, `Workspace Initialization` to option 4, `9router
Provider Connections` to option 5, and `CLI Help` to option 6; option 0 exits. The
9router submenu offers a provider choice — Antigravity, Kilo Code, or Cline — then
prompts for the profile CSV path, dashboard URL, dashboard password, headless mode,
skip-existing flag, inter-profile delay, CAPTCHA/2FA wait, and an optional single
target profile, and dispatches the connection through the 9router aggregate.

#### Business Logic
- The wizard requires an interactive terminal (a TTY on stdin); on a non-TTY
  stream it logs a warning and returns without running the menu loop.
- Each main-menu option routes to the matching submenu, which collects the
  prompted values and dispatches the same command handlers the parser path uses.
- The 9router submenu builds the provider-connection request from the prompted
  values (provider op, CSV path, dashboard URL, dashboard password, headless,
  skip-existing, delay, CAPTCHA/2FA wait, optional target profile) and reports a
  per-profile `ok`/total connection summary when a batch runs.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.
- When stdin hits EOF or the user interrupts mid-prompt, the wizard terminates the
  active loop and returns to the main menu instead of crashing.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | User numeric menu selections plus prompted values (text, boolean, float, browser name) |
| **Output** | Same command-handler output as the parser path; a `Done: ok/total` summary line for a 9router batch |
| **Protocol** | `cmd_interactive(args)` → `run_interactive_wizard(surface)` |
| **Method** | `CliInteractiveWizard.run()` dispatches main-menu choice to the matching submenu (`_interactive_profile_menu`, `_interactive_password_menu`, `_interactive_google_menu`, `_interactive_workspace_menu`, `_interactive_9router_menu`) |
| **Event** | cli.interactive.invoked |
| **Error** | Handler errors surface as `BraveAutomationError` subclasses after being logged; a failed 9router connection raises `ConfigurationError` with the provider op in the message. |

#### Test
| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Capability is initialized on a TTY | The caller invokes the primary method | The main menu is printed and each choice routes to its submenu; the 9router submenu dispatches a provider connection and prints a `Done: ok/total` summary |
| Capability is initialized on a non-TTY stream | The caller invokes the primary method | A warning is logged and the wizard returns without entering the menu loop |
| A prompt hits EOF or is interrupted | The caller raises `_MenuExit` from a submenu | The wizard returns to the main menu instead of propagating the interrupt |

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
