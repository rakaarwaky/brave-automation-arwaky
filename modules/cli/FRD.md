# FRD — Command-Line Interface Module (`modules/cli`)

## Reference

- PRD: [../../PRD.md](../../PRD.md)
- Backlog: [BACKLOG.md](BACKLOG.md)

## System Overview

The CLI module is the primary user-facing orchestrator for `baa`. It parses
command-line arguments and interactive menu selections, then dispatches each
request to the underlying feature aggregates (`profile`, `password`, `google`,
`workspace`) with consistent structlog formatting and uniform error handling.

The module is composed of four cooperating parts:

| Part | Role |
|------|------|
| Command Surface | Smart surface. Holds one command handler per verb, translates parsed arguments into feature request envelopes, and renders aggregate responses as terminal output. |
| Parser Builder | Declares the `baa` program, its subcommands, flags, defaults, and help text as an argparse tree. |
| Interactive Wizard | TTY menu loop that walks the user through the same command handlers with prompted defaults. |
| Composition Root | Constructs a wired command surface with all feature aggregates injected, so handlers stay free of wiring logic. |

The CLI itself is deliberately thin: it owns argument parsing, output
formatting, and confirmation prompts, but every business decision is delegated
to a feature aggregate through the shared request/response envelopes.

## Functional Requirements

### FR-CLI-001: Route subcommands to feature handlers

- **Description**: The CLI parses command-line arguments with `argparse` and
  dispatches each verb to exactly one command handler on the command surface.
  Every handler returns void and logs its results; failures surface as
  `BraveAutomationError` subclasses.
- **Input**: Parsed argument namespace — the verb's flags (`--csv`,
  `--browser`, `--dry-run`, `--yes`, `--headless`), positional `names` where
  the verb accepts them, and the CSV path the verb reads or writes.
- **Command surface**:
  - `baa --list`: print every Brave profile folder detected on the local machine.
  - `baa init [--dir PATH]`: provision the workspace — template `profile.csv`,
    `.baa/` symlinks into XDG paths, and `.gitignore` entries.
  - `baa interactive` / `baa -i`: launch the TTY menu (see FR-CLI-003).
  - `baa profile list [--csv PATH] [--browser BROWSER]`: print the browser
    user-data directory, all mapped profile folders, and which `profile.csv`
    entries are still missing.
  - `baa profile ensure [NAMES] [--csv PATH] [--browser BROWSER] [--dry-run] [--yes]`:
    create any profile that `profile.csv` declares but the browser lacks.
    `import` is an alias of this verb.
  - `baa profile export [--csv PATH] [-o PATH] [--browser BROWSER]`: write the
    registered browser profiles back into a CSV file.
  - `baa profile reset [NAMES] [--browser BROWSER] [--yes]`: wipe non-Default
    profiles from `Local State` and the filesystem.
  - `baa profile sync [NAMES] [--source NAME] [--code CODE] [--browser BROWSER] [--headless]`:
    join the given profiles to a Brave Sync Chain.
  - `baa password list [--csv PATH]`: print configured credentials with the
    password field masked.
  - `baa password generate [--csv PATH] [--all-dir DIR]`: write the native
    Chromium password CSV for Brave Password Manager.
  - `baa password export [--csv PATH] [--output PATH] [--all-dir DIR]`: merge
    configured and browser-stored passwords into one CSV file.
  - `baa password import [--csv PATH] [--no-sync]`: validate a Chromium
    password CSV and mirror it into every browser profile.
  - `baa password reset [--yes] [-y]`: wipe saved passwords from every browser
    profile, requiring `--yes` in non-interactive mode.
  - `baa google login [--csv PATH] [--profile NAME] [--headless] [--delay S] [--no-session]`:
    run Google login automation for the profiles in `profile.csv`.
  - `baa google logout [NAME | --profile NAME] [--headless]`: run Google logout
    for a single profile; a missing name is a `ConfigurationError`.
  - `baa google session list`: print saved Google session cookies per profile.
  - `baa google session clear [NAME | --profile NAME] [--yes]`: clear saved
    session cookies for one profile or all of them.
- **Output**: Structured log lines on stdout and stderr — profile folders,
  per-profile outcome records, credential records with the password masked,
  and per-verb summary counts. Every handler returns void.
- **Business Rules**: Validation logic and constraints the router enforces
  before and after the aggregate call:
  - A missing `profile.csv` on `baa profile list` logs the absence and exits
    normally; on `baa profile ensure` it raises `ConfigurationError`.
  - `--browser` accepts only the supported browsers and defaults to `brave`.
  - `--dry-run` reports what would be created without touching `Local State`.
  - Passwords are never printed in cleartext; the field renders as `********`.
- **Edge Cases**: Boundary conditions and their handling:
  - `baa profile ensure` with no positional names falls back to every CSV
    entry; an empty CSV raises `ConfigurationError`.
  - `baa google logout` with neither a positional nor `--profile` name raises
    `ConfigurationError`.
  - `baa password reset` in a non-interactive shell without `--yes` raises
    `ConfigurationError`.
  - An unknown subcommand or invalid flag never reaches a handler: the parser
    prints usage and exits `2`.
  - The `import` profile verb is an alias of `ensure` and shares its rules.
- **Error Handling**: Discovery, provisioning, and automation failures are
  raised as `BraveAutomationError` subclasses from the handler after the
  aggregate response is logged; confirmation refusals surface as
  `ConfigurationError`.

### FR-CLI-002: Handle interrupt signals cleanly

- **Description**: The CLI registers handlers for `SIGINT` and `SIGTERM` at
  entry. On interrupt it runs every registered shutdown hook in reverse order,
  suppresses exceptions raised by individual hooks, reports the cleanup on
  stderr, and exits with `130` for `SIGINT` or `143` for `SIGTERM` — never a
  traceback.
- **Input**: Process signals intercepted by the registered handlers.
- **Output**: Shutdown hooks run, a cleanup line on stderr, and exit code
  `130` for `SIGINT` or `143` for `SIGTERM` — never a traceback.
- **Business Rules**: Validation logic and constraints the signal path
  enforces:
  - Shutdown hooks are collected in registration order and run in reverse.
  - A failing hook must not prevent the remaining hooks from running.
- **Edge Cases**: Boundary conditions and their handling:
  - A hook raising is suppressed so the next hook still runs.
  - `SIGTERM` reuses the `SIGINT` path but exits `143`.
  - No hook registered: the handlers still exit with the coded value.
- **Error Handling**: Exceptions inside a hook are swallowed; the process
  always exits with the signal-appropriate code.

### FR-CLI-003: Provide an interactive menu mode

- **Description**: When `baa` is invoked without a subcommand on a TTY, or
  explicitly via `baa -i` / `baa interactive`, the CLI offers a numbered menu
  that drives the same command handlers as the parser.
- **Menu hierarchy**:
  - **Main menu `[0-5]`**: 1 Profile Management, 2 Password Management,
    3 Google Automation, 4 Workspace Initialization, 5 CLI Help, 0 Exit.
  - **Profile submenu `[0-4]`**: 1 List, 2 Import, 3 Export, 4 Reset, 0 Back.
  - **Password submenu `[0-4]`**: 1 List, 2 Import, 3 Export, 4 Reset, 0 Back.
  - **Google submenu `[0-2]`**: 1 Login, 2 Logout, 0 Back.
- **Business Rules**: Validation logic and constraints the menu enforces:
  - Every prompt offers a sensible default (paths, browser, flags).
  - `Ctrl+C` and `Ctrl+D` exit the menu gracefully without a traceback.
  - On a non-TTY stdin the CLI refuses interactive mode and points the user at
    `baa --help`; the parser remains fully usable when piped.
- **Input**: The user's numeric menu selections plus prompted values for
  paths, browser, and boolean flags.
- **Output**: Each selection invokes the same command handler the parser
  would, so the verb's normal structured log output; `0` at the main menu
  exits the loop cleanly.
- **Business Rules**: Validation logic and constraints the menu enforces:
  - Every prompt offers a sensible default (paths, browser, flags).
  - Submenus return to the main menu on `0`.
  - On a non-TTY stdin the CLI refuses interactive mode and points the user at
    `baa --help`; the parser remains fully usable when piped.
  - Only one wizard instance drives the command surface at a time.
- **Edge Cases**: Boundary conditions and their handling:
  - `Ctrl+C` and `Ctrl+D` exit the menu gracefully without a traceback.
  - Non-numeric or out-of-range input is rejected and the menu re-prompts.
  - Piped stdin refuses the wizard outright; the user is pointed at the
    non-interactive verbs.
- **Error Handling**: A menu interrupt raises the wizard's internal exit
  signal, which the loop converts into a clean return; handler errors surface
  as `BraveAutomationError` subclasses after being logged.

## API Contract

### Protocol API

The CLI's protocol surface is its command surface: one method per verb the
parser can dispatch. All methods take the parsed argument namespace and return
void, logging their output.

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| `cmd_list(args)` | Parsed namespace | Profile folders logged | `BraveAutomationError` on discovery failure | `cli.list.invoked` | Print every Brave profile folder detected locally. |
| `cmd_init(args)` | `--dir` target directory | XDG locations and symlinks logged | `ConfigurationError` when the workspace cannot be initialized | `cli.init.invoked` | Provision the workspace and link it into XDG paths. |
| `cmd_interactive(args)` | Optional namespace | TTY menu loop | Warning and early return on non-TTY stdin | `cli.interactive.invoked` | Launch the interactive wizard on the command surface. |
| `cmd_profile_list(args)` | `--csv`, `--browser` | User-data dir, mapped profiles, missing entries logged | `BraveAutomationError` on discovery failure | `cli.profile.list.invoked` | Report mapped profiles and which CSV entries are missing. |
| `cmd_profile_ensure(args)` | `names`, `--csv`, `--browser`, `--dry-run`, `--yes` | Created/existing/skipped outcomes logged | `ConfigurationError` when no names and no CSV entries exist | `cli.profile.ensure.invoked` | Create every profile the CSV declares but the browser lacks. |
| `cmd_profile_import(args)` | `names`, `--csv`, `--browser`, `--dry-run`, `--yes` | Creation outcomes logged | `ConfigurationError` when no entries are found | `cli.profile.import.invoked` | Alias entry point that forwards to profile ensure. |
| `cmd_profile_export(args)` | `--csv`/`-o`, `--browser` | Registered profiles written to CSV | `BraveAutomationError` on write failure | `cli.profile.export.invoked` | Write registered browser profiles into a CSV file. |
| `cmd_profile_reset(args)` | `names`, `--browser`, `--yes` | Removed profiles logged | `ConfigurationError` when confirmation is refused | `cli.profile.reset.invoked` | Wipe non-Default profiles from Local State and disk. |
| `cmd_profile_sync(args)` | `names`, `--source`, `--code`, `--browser`, `--headless` | Joined count and per-profile status logged | `BraveAutomationError` on sync failure | `cli.profile.sync.invoked` | Join profiles to a Brave Sync Chain. |
| `cmd_password_list(args)` | `--csv` | Credentials logged with masked passwords | `BraveAutomationError` on CSV failure | `cli.password.list.invoked` | List configured credentials with passwords masked. |
| `cmd_password_generate(args)` | `--csv`, `--all-dir` | Native password CSV written | `BraveAutomationError` on generation failure | `cli.password.generate.invoked` | Generate the native Chromium password CSV. |
| `cmd_password_export(args)` | `--csv`, `--output`, `--all-dir` | Merged CSV written | `BraveAutomationError` on export failure | `cli.password.export.invoked` | Merge configured and browser passwords into one CSV. |
| `cmd_password_import(args)` | `--csv`, `--no-sync` | Entry count and accounts logged | `BraveAutomationError` on validation failure | `cli.password.import.invoked` | Validate a Chromium password CSV and mirror it into profiles. |
| `cmd_password_reset(args)` | `--yes`/`-y` | Profiles reset and entries deleted logged | `ConfigurationError` without `--yes` in non-interactive mode | `cli.password.reset.invoked` | Wipe saved passwords from every browser profile. |
| `cmd_google_login(args)` | `--csv`, `--profile`, `--headless`, `--delay`, `--no-session` | Per-profile status summary logged | `ConfigurationError` when the CSV is missing | `cli.google.login.invoked` | Run Google login automation from `profile.csv`. |
| `cmd_google_logout(args)` | `--profile` or positional name, `--headless` | Logout status logged | `ConfigurationError` when no profile name is given | `cli.google.logout.invoked` | Run Google logout for one profile. |
| `cmd_google_session_list(args)` | None | Saved sessions with cookie counts logged | `BraveAutomationError` on lookup failure | `cli.google.session.list.invoked` | List saved Google session cookies per profile. |
| `cmd_google_session_clear(args)` | `--profile` or positional name, `--yes` | Cleared sessions logged | `ConfigurationError` when no name and no sessions exist | `cli.google.session.clear.invoked` | Clear saved session cookies for one or all profiles. |

### Aggregate API

The command surface exposes a single `execute`-style dispatch to each feature
aggregate via its injected contract. Each row below is one aggregate call the
CLI performs; the CLI never touches feature internals directly.

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| `IProfileAggregate.execute(ProfileRequest)` | `op="ensure_profiles"`, `names`, `user_data_dir`, `dry_run`, `force`, `csv_path` | Payload of per-profile outcomes with `dir_name` and `status` | `BraveAutomationError` on provisioning failure | `profile.execute.requested` | Provision browser profiles from the CSV. |
| `IProfileAggregate.execute(ProfileRequest)` | `op="sync_profiles"`, `source_profile`, `target_profiles`, `sync_code`, `headless`, `browser_type` | Payload with `source_profile`, `sync_code`, `joined_count`, `total_targets`, `outcomes` | `BraveAutomationError` on sync failure | `profile.execute.requested` | Join profiles to a Brave Sync Chain. |
| `IPasswordAggregate.execute(PasswordRequest)` | `op="list_credentials"`, `csv_path` | Mapping of profile name to masked credential record | `BraveAutomationError` on CSV failure | `password.execute.requested` | Load configured credentials for display. |
| `IPasswordAggregate.execute(PasswordRequest)` | `op="export_passwords"`, `csv_path`, `output_all_dir`, `output_file` | Payload describing the generated CSV artifacts | `BraveAutomationError` on generation failure | `password.execute.requested` | Generate the native password CSVs. |
| `IPasswordAggregate.execute(PasswordRequest)` | `op="import_password_csv"`, `csv_path`, `sync_profiles` | Mapping of profile name to imported credential record | `BraveAutomationError` on validation failure | `password.execute.requested` | Validate and mirror a password CSV into profiles. |
| `IPasswordAggregate.execute(PasswordRequest)` | `op="reset_passwords"` | Payload with `profiles_reset` and `total_deleted` | `BraveAutomationError` on reset failure | `password.execute.requested` | Wipe saved passwords from all profiles. |
| `IGoogleAggregate.execute(GoogleRequest)` | `op="login"`, `csv_path`, `profile_name`, `headless`, `delay_between`, `persist_session` | Response with per-profile `status` and `message` outcomes | `BraveAutomationError` on automation failure | `google.execute.requested` | Run Google login automation. |
| `IGoogleAggregate.execute(GoogleRequest)` | `op="logout"`, `profile_name`, `headless` | Payload with `status` and `message` | `BraveAutomationError` on automation failure | `google.execute.requested` | Run Google logout for one profile. |
| `IGoogleAggregate.execute(GoogleRequest)` | `op="list_sessions"` | Mapping of profile name to session cookie record | `BraveAutomationError` on lookup failure | `google.execute.requested` | List saved Google session cookies. |
| `IGoogleAggregate.execute(GoogleRequest)` | `op="clear_session"`, `profile_name` | Boolean of whether cookies were cleared | `BraveAutomationError` on clear failure | `google.execute.requested` | Clear saved session cookies for a profile. |
| `IWorkspaceAggregate.initialize_workspace(target_dir)` | Target directory path | Payload with `target_dir`, `xdg` locations, and `symlinks` | `ConfigurationError` when initialization fails | `workspace.initialize.requested` | Provision the workspace and its XDG symlinks. |

## Integration Points

| System | Direction | Purpose | Failure mode |
|--------|-----------|---------|--------------|
| Terminal / shell | Outbound | Render every command result as structlog key-value output on stdout and stderr. | Log call raises; process exits non-zero with a traceback. |
| Console script entry | Inbound | Packaging declares `baa` and `brave-automation-arwaky` as console scripts that call the CLI router entry point. | Entry point missing; `baa` is not on `PATH`. |
| Parser builder | Inbound | Declares the argparse tree — subcommands, flags, defaults, help text — that the router dispatches against. | Unknown subcommand or invalid flag; `argparse` prints usage and exits `2`. |
| Interactive wizard | Inbound | TTY menu loop that prompts for paths, browser, and flags, then invokes the same command handlers. | Non-TTY stdin; wizard refuses to run and the CLI falls back to parser help. |
| Composition root | Inbound | Builds the command surface with all feature aggregates wired in, so handlers carry no wiring logic. | Wiring fails; the surface cannot be constructed and the CLI aborts at startup. |
| Profile aggregate | Outbound | Provisions, exports, resets, and syncs browser profiles through the shared contract. | Aggregate returns an error response or raises; handler propagates it to the user. |
| Password aggregate | Outbound | Lists, generates, imports, and wipes native browser passwords through the shared contract. | Aggregate returns an error response or raises; handler propagates it to the user. |
| Google aggregate | Outbound | Drives Google login, logout, and session-cookie management through the shared contract. | Aggregate returns an error response or raises; handler propagates it to the user. |
| Workspace aggregate | Outbound | Initializes the workspace directory and its XDG symlinks. | Aggregate returns an error response or raises; handler propagates it to the user. |
| OS signals | Inbound | `SIGINT`/`SIGTERM` trigger registered shutdown hooks before a coded exit. | A hook raises; it is suppressed so the remaining hooks still run. |
| `Local State` / browser profile data | Outbound | Profile and password verbs act on the browser's on-disk state through the aggregates. | Browser is running; safety guards refuse to edit unless forced. |

## Non-functional Requirements

| Metric | Target | Measurement method |
|--------|--------|--------------------|
| Command latency (no browser interaction) | Under 1 second from parse to first log line for `list`, `profile list`, and `password list` | Time the CLI from process start to first output on a warm cache. |
| Command latency (browser interaction) | Under 30 seconds per profile for `google login` excluding user-led browser waits | Time the aggregate call per profile with `--headless` on a fixed test CSV. |
| Startup overhead | Parser construction under 50 milliseconds | Time parser construction in a loop and take the median. |
| Output readability | Every log line carries a message plus structured key-value pairs, never bare dicts | Inspect each handler's log calls against the structured-logging convention. |
| Password disclosure | Zero cleartext passwords in any CLI output | Grep every handler's rendered output for the known test password value. |
| Exit-code correctness | `0` on success, `130` on `SIGINT`, `143` on `SIGTERM`, non-zero on error | Run each verb against success and failure fixtures and capture `$?`. |
| Signal-handling safety | All registered shutdown hooks run before exit even when one raises | Register a raising hook and a recording hook, send `SIGINT`, verify both ran. |
| Error transparency | Every failure surfaces as a `BraveAutomationError` subclass with a message, never a raw traceback | Run each verb against its failure fixture and inspect the raised type. |
| Non-interactive usability | Every verb completes without a TTY when its confirmation flag is passed | Pipe each command under a non-TTY stdin and assert it exits `0` or errors cleanly. |
| Help completeness | Every subcommand and flag exposes help text and a default value | Render `--help` for each subcommand and check every flag has help and a default. |
| Determinism | Repeating a read-only verb yields identical output on identical inputs | Run `profile list` and `password list` twice on a fixed fixture and diff the output. |

## Test Scenarios

- `baa --list` prints every Brave profile folder discovered on the machine.
- `baa init --dir PATH` creates the template `profile.csv`, `.baa/` symlinks
  into XDG paths, and `.gitignore` entries, then reports each link.
- `baa profile list` prints the browser user-data directory, every mapped
  profile folder, and the `profile.csv` entries still missing.
- `baa profile list` on a missing CSV logs the absence and exits `0`.
- `baa profile ensure` creates every CSV-declared profile the browser lacks
  and reports created, existing, and skipped outcomes.
- `baa profile ensure` with no names and no CSV raises a `ConfigurationError`.
- `baa profile ensure --dry-run` reports what would be created and leaves
  `Local State` untouched.
- `baa profile export` writes registered browser profiles into the CSV path.
- `baa profile reset` removes non-Default profiles from `Local State` and disk.
- `baa profile reset` without `--yes` in a non-interactive shell aborts.
- `baa profile sync` joins the named profiles to a Sync Chain and reports the
  joined count plus per-profile status.
- `baa password list` prints configured credentials with the password field
  rendered as `********`.
- `baa password generate` writes the native Chromium password CSV and the
  per-profile CSVs.
- `baa password import` validates a Chromium password CSV and reports the
  entry count per profile.
- `baa password import --no-sync` validates without touching profile databases.
- `baa password reset` wipes saved passwords and reports profiles reset and
  entries deleted.
- `baa password reset` in a non-interactive shell without `--yes` raises a
  `ConfigurationError`.
- `baa google login` runs login automation for every CSV profile and prints a
  per-profile status summary.
- `baa google login` on a missing CSV raises a `ConfigurationError`.
- `baa google logout NAME` runs logout for that profile and prints its status.
- `baa google logout` with no name raises a `ConfigurationError`.
- `baa google session list` prints saved session cookies with a count per
  profile, or reports that none exist.
- `baa google session clear NAME` clears that profile's cookies; with no name
  it prompts or clears all sessions under `--yes`.
- `SIGINT` mid-command runs every shutdown hook in reverse order and exits
  `130` without a traceback, even when a hook raises.
- `SIGTERM` exits `143` through the same hook path.
- `baa -i` on a TTY opens the main menu; choosing `0` exits cleanly.
- `baa` with no subcommand on a TTY opens the main menu.
- `baa interactive` on a non-TTY stdin warns and returns without running the
  menu.
- `Ctrl+C` and `Ctrl+D` inside the menu exit gracefully without a traceback.
- An unknown subcommand or invalid flag makes the parser print usage and exit
  `2`.
- Every password-rendering path masks the value; a grep of the output for the
  cleartext test password finds nothing.

## Assumptions & Constraints

- The CLI assumes a Linux desktop with Brave installed and a writable user
  data directory; discovery and provisioning verbs are meaningless without one.
- The CLI is a thin surface layer: it assumes every business rule lives in a
  feature aggregate and only translates arguments, formats output, and asks
  confirmations.
- Read-write verbs assume the browser is not running unless the user passes
  the force/confirm flag, because Brave holds `Local State` open.
- Interactive mode assumes a TTY on stdin; piped or CI environments must use
  the parser verbs with explicit confirmation flags.
- Google automation assumes a visible or headless Chromium instance reachable
  by the browser feature, plus valid credentials in `profile.csv`.
- The CLI targets Python 3.10+ and depends on `structlog` for output and
  `pydantic` for shared envelope validation.
- Argument parsing follows the argparse convention: unknown input exits `2`
  with a usage message rather than raising a domain error.

## Glossary

- **Command Surface** — The smart surface object that holds one handler per
  verb, translates parsed arguments into feature request envelopes, and renders
  the aggregate response as terminal output.
- **Parser Builder** — The function that constructs the `baa` argparse tree:
  subcommands, flags, defaults, choices, and help text.
- **Interactive Wizard** — The TTY menu loop that prompts for paths, browser,
  and flags, then invokes the same command handlers as the parser.
- **Composition Root** — The wiring point that constructs a command surface
  with every feature aggregate injected.
- **Verb** — One word of the command surface (`list`, `ensure`, `export`,
  `reset`, `sync`, `generate`, `import`, `login`, `logout`); each maps to
  exactly one handler.
- **Feature Aggregate** — A feature's `execute` entry point behind a shared
  contract (`profile`, `password`, `google`, `workspace`); the CLI's only path
  into feature behaviour.
- **Request Envelope** — The frozen dataclass the CLI builds to call an
  aggregate: a mandatory `op` plus optional fields such as `csv_path`,
  `names`, `user_data_dir`, `dry_run`, `force`, `headless`, or
  `persist_session`.
- **Shutdown Hook** — A teardown callback registered on the command surface
  and run in reverse order on `SIGINT`/`SIGTERM` before the coded exit.
- **Masked Password** — The `********` rendering every CLI output uses in
  place of a cleartext credential.
- **Local State** — Brave's JSON registry of profiles; the profile verbs
  operate on it through the profile aggregate.
- **Native Password CSV** — The Chromium-standard CSV the password verbs
  generate so Brave's built-in Password Manager imports it without a master
  password or extension.
- **TTY** — An interactive terminal on stdin; its presence decides whether the
  wizard may run.
