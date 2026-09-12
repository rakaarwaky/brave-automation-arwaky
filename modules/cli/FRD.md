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

- **Description**: Parses command-line arguments using `argparse` and dispatches to feature handlers using CSV as the primary input/output format with a symmetrical 4-verb command architecture (`list`, `import`, `export`, `reset`).
- **Commands**:
  - `baa --list`: Quick profile discovery.
  - `baa init [--dir PATH]`: Workspace provisioning (creates template `profile.csv`, `.baa/` symlinks, `.gitignore`).
  - **Profile Management**:
    - `baa profile list [--csv PATH] [--browser BROWSER]`: Mapped profiles and missing profiles report based on `profile.csv`.
    - `baa profile import [NAMES] [--csv PATH] [--browser BROWSER] [--dry-run] [--yes]`: Import/provision profiles from `profile.csv` (aliased as `ensure`).
    - `baa profile export [--csv PATH] [--browser BROWSER]`: Export registered browser profiles into `profile.csv`.
    - `baa profile reset [NAMES] [--browser BROWSER] [--yes]`: Safely wipe non-Default browser profiles from `Local State` and filesystem.
  - **Password Management**:
    - `baa password list [--csv PATH]`: Masked credential listing from `profile.csv` or `passwords.csv`.
    - `baa password import [--csv PATH] [--no-sync]`: Import Chromium password CSV (`passwords.csv`) and synchronize directly into all Brave profile SQLite `Login Data` databases.
    - `baa password export [--csv PATH] [-o OUTPUT]`: Export all Brave profile logins and input CSVs into single `passwords.csv` (aliased as `generate`).
    - `baa password reset [--yes]`: Wipe all saved credentials across all Brave profiles' SQLite databases.
  - **Google Automation**:
    - `baa google login [--csv PATH] [--profile NAME] [--headless] [--delay SECS] [--no-session]`: Automated Google login from `profile.csv`.
    - `baa google logout --profile NAME [--headless]`: Automated Google logout.
    - `baa google session list|clear`: Session cookie management.
- **Error Handling**: Catches `ConfigurationError`, `BraveAutomationError`, and unexpected exceptions, logging user-friendly messages and exiting with code 1.

### FR-002: Signal Handling

- **Description**: Intercepts `SIGINT` (Ctrl+C) and `SIGTERM` for clean process termination without stack traces.

### FR-003: Interactive Menu Mode

- **Description**: Provides an interactive terminal menu when `baa` is run without subcommands in an interactive TTY session, or explicitly via `baa -i` / `baa interactive`.
- **Menu Hierarchy**:
  - **Main Menu `[0-5]`**:
    1. Profile Management (List, Import, Export, Reset)
    2. Password Management (List, Import, Export, Reset)
    3. Google Automation (Login, Logout)
    4. Workspace Initialization
    5. CLI Help
    0. Exit
  - **Profile Submenu `[0-4]`**:
    1. List Profile (`cmd_profile_list`)
    2. Import Profile (`cmd_profile_ensure`)
    3. Export Profile (`cmd_profile_export`)
    4. Reset Profile (`cmd_profile_reset`)
    0. Back to Main Menu
  - **Password Submenu `[0-4]`**:
    1. List Password (`cmd_password_list`)
    2. Import Password (`cmd_password_import`)
    3. Export Password (`cmd_password_export`)
    4. Reset Password (`cmd_password_reset`)
    0. Back to Main Menu
  - **Google Submenu `[0-2]`**:
    1. Login (`cmd_google_login`)
    2. Logout (`cmd_google_logout`)
    0. Back to Main Menu
- **Features**:
  - Interactive prompts with sensible default values (paths, browser types, flags).
  - Graceful exit on `Ctrl+C` or `Ctrl+D` (`_MenuExit`).
  - Fallback to standard `argparse` help in non-interactive/piped environments.


## API Contract

| Operation | Input | Output | Description |
|-----------|-------|--------|-------------|
| `main()` | None (reads `sys.argv`) | None (exits or logs) | Primary CLI entry point |

## Integration Points

- **Console Script**: Declared in `pyproject.toml` as `baa = modules.cli.main:main`.
- **Internal**: Orchestrates `modules/profile`, `modules/password`, `modules/google`, and `modules/workspace`.

## Non-functional Requirements (Detailed)

- **UX**: Clear structlog output with consistent key-value formatting.
- **Robustness**: Graceful error handling prevents raw Python tracebacks from cluttering the terminal during expected configuration failures.

## Test Scenarios / QA Checklist

- [x] `baa --help` exits with code 0.
- [x] Subcommands route to correct functions.
- [x] Dry-run flags prevent mutating state.

## Reference

- PRD: [PRD.md](../PRD.md)
