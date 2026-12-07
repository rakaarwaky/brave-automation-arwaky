# Changelog

This changelog shows the current release only.
Older releases are available as git tags on GitHub Releases.

## [0.3.0] - 2026-12-07

### Added

- *(cli)* Add 9router provider-connection interactive menu (#25)

### Fixed

- Resolve CI failures on pr-babysit config PR
- Resolve remaining CI failures (tests, AES706, FRD protocol count)
- Resolve AES609 and AES706 violations on pr-babysit config PR
- *(9router)* Target standalone "Add" button for kilocode device-auth (#20)
- *(9router)* Harden kilocode device-auth batch (chooser, CDP, fault isolation) (#21)
- *(9router)* Target standalone "Add" button and callback input for Cline (#23)

### Other

- Replace hardcoded home paths with $HOME in omniroute capabilities

- Use $HOME instead of /home/raka for storage DB and session cookie paths
- Improves portability across user environments
- PR-BAA-009 Multi-Profile Browser Execution (6-PR DAG) (#13)
- Add 9router provider-connection feature module (agy, kilocode, cline)

- Second gateway vendor alongside OmniRoute: dashboard at :20128,
  SQLite at ~/.9router/db with camelCase providerConnections table
  (first-class email column) vs OmniRoute's JSON payload table
- Shared kernel: INineRouter{Aggregate,Agy,Kilocode,Cline} protocols,
  constants (antigravity/cline/kilocode provider keys, paths), and
  stateless sqlite helper for existing-connection reads
- Feature module: NineRouterOrchestrator dispatches agy/kilocode/cline
  verbs on the shared OmniRouteRequest envelope; kilocode is a sync
  device-auth flow, cline is OAuth redirect, agy is async with CDP
  attach + dashboard-only callback fallback
- NineRouterContainer wires DI per AES406 with cached capability
  properties; packages live under 9router/ (digit-leading) and are
  imported via importlib as modules.shared.src.ninerouter
- Reorganize browser capability modules and rename lifecycle protocol (#18)

- Rename IBrowserExecutorProtocol to IBrowserLifecycleProtocol to reflect
  process lifecycle responsibility rather than page execution
- Move BrowserExecCapability into capabilities_browser_executor.py and
  BrowserProcessExecutor into new capabilities_browser_lifecycle.py
- Merge BrowserScreenshotCapability into BrowserExecCapability and remove
  the standalone screenshot module
- Require Playwright for CDP connections instead of optional fallback
- Drop unused BrowserContainer getters for exec/screenshot/kind/flusher
- Add 9router provider automation feature (PR-BAA-008)

Implements a 9router clone of the OmniRoute provider automation targeting
localhost:20128, exposing `baa nr agy|kilocode|cline` CLI commands. Wires
NineRouterContainer into the application and CLI containers, adds a password
parameter to kilocode device-auth flow with CDP timeout and Google password
auto-fill, and renames FR-9RT requirement IDs to FR-9ROUTER. Includes
acceptance, smoke, integration, e2e, and dogfood tests.
- Remove OmniRoute provider automation feature

- Delete the omniroute module, shared contracts, tests, and CLI omni command.
- Update docs and roadmap to remove the OmniRoute PR and its dependency.
- Clarify 9router is now the standalone provider feature.
- Rename 9router requirement IDs

- Rename FR-9ROUTER requirement IDs to FR-NR across backlog and FRD.
- Add NINE_ROUTER_PROVIDER_TABLE_ALIAS to the 9router protocol contract.
- Import existing provider emails directly in the CLI root entry.
- Narrow overlay-dismiss exception handling to known runtime errors.
- Add ninerouter module source symlink

- Expose the shared module source through the 9router package path for imports.
