# FRD — Command-Line Interface Module (`modules/cli`)

## System Overview

The CLI module serves as the primary user-facing orchestrator for `baa`. It translates command-line flags and subcommands into underlying feature calls (`profile`, `password`, `workspace`) with consistent formatting and robust error handling.

```text
┌────────────────────────────────────────────────────────┐
│                      modules/cli                       │
├───────────────────────────┬────────────────────────────┤
│  surface_cli_command.py   │   surface_cli_parser.py    │
│  (Command Surface/Router) │  (Argparse Router Builder) │
├───────────────────────────┼────────────────────────────┤
│ surface_cli_interactive.py│    root_cli_container.py   │
│   (Interactive Wizard)    │       (DI Container)       │
└───────────────────────────┴────────────────────────────┘
```

## Functional Requirements

### FR-001: Subcommand Routing

- **Description**: Parses command-line arguments using `argparse` and dispatches to feature handlers using CSV as the primary input/output format.
- **Commands**:
  - `baa --list`: Quick profile discovery.
  - `baa init [--dir PATH]`: Workspace provisioning (creates template `profile.csv`).
  - `baa profile list [--csv PATH] [--browser BROWSER]`: Mapped profiles and missing profiles report based on `profile.csv`.
  - `baa profile ensure [NAMES] [--csv PATH] [--browser BROWSER] [--dry-run] [--yes]`: Profile creation from `profile.csv`.
  - `baa password list [--csv PATH]`: Masked credential listing from `profile.csv` or `passwords.csv`.
  - `baa password generate [--csv PATH] [--all-dir DIR] [--profile-dir DIR]`: Native password CSV export from `profile.csv`.
  - `baa password import [--csv PATH]`: Validate and parse Chromium password CSV (`passwords.csv`).
  - `baa google login [--csv PATH] [--profile NAME] [--headless] [--delay SECS]`: Automated Google login from `profile.csv`.
  - `baa google logout [--profile NAME] [--headless]`: Automated Google logout.
  - `baa google session list|clear`: Session cookie management.
- **Error Handling**: Catches `ConfigurationError`, `BraveAutomationError`, and unexpected exceptions, logging user-friendly messages and exiting with code 1.

### FR-002: Signal Handling

- **Description**: Intercepts `SIGINT` (Ctrl+C) and `SIGTERM` for clean process termination without stack traces.

### FR-003: Interactive Menu Mode

- **Description**: Provides an interactive terminal menu when `baa` is run without subcommands in an interactive TTY session, or explicitly via `baa -i` / `baa interactive`.
- **Features**:
  - Menu navigation for Profiles, Passwords, Google Automation, and Workspace Init.
  - Interactive prompts with sensible default values (paths, browser types, flags).
  - Graceful exit on `Ctrl+C` or `Ctrl+D` (`_MenuExit`).
  - Fallback to standard `argparse` help in non-interactive/piped environments.

## API Contract

| Operation | Input | Output | Description |
|-----------|-------|--------|-------------|
| `main()` | None (reads `sys.argv`) | None (exits or logs) | Primary CLI entry point |

## Integration Points

- **Console Script**: Declared in `pyproject.toml` as `baa = modules.cli.main:main`.
- **Internal**: Orchestrates `modules/profile`, `modules/password`, and `modules/workspace`.

## Non-functional Requirements (Detailed)

- **UX**: Clear structlog output with consistent key-value formatting.
- **Robustness**: Graceful error handling prevents raw Python tracebacks from cluttering the terminal during expected configuration failures.

## Test Scenarios / QA Checklist

- [x] `baa --help` exits with code 0.
- [x] Subcommands route to correct functions.
- [x] Dry-run flags prevent mutating state.

## Reference

- PRD: [PRD.md](../../PRD.md)
