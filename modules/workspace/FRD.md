# FRD — Workspace Provisioner Module (`modules/workspace`)

## Reference

- PRD: [PRD.md](../../PRD.md)
- Backlog: [BACKLOG.md](BACKLOG.md)

## System Overview

The Workspace module implements repository and workspace environment provisioning (`baa init`), establishing isolated XDG directories, linking local `.baa/` shortcuts, generating private `profile.csv` credential templates, and configuring `.gitignore`.

The module follows the **1 FR = 1 Capability** design, where each Functional Requirement declares what a specific capability can do:

```text
┌────────────────────────────────────────────────────────┐
│                   modules/workspace                    │
├────────────────────────────────────────────────────────┤
│  Agent Orchestrator: WorkspaceOrchestrator             │
│  DI Container:       WorkspaceContainer                │
├────────────────────────────────────────────────────────┤
│  FR-WORKSPACE-001: Workspace Initialization Capability │
│          (WorkspaceProvisioner)                        │
└────────────────────────────────────────────────────────┘
```

## Functional Requirements

### FR-WORKSPACE-001: Symlink and XDG Directory Provisioning

- **Description**: Ensures standard XDG directories (`config`, `data`, `state`, `cache`) exist under `$XDG_*/baa` with mode `0700`, creates the `.baa/` directory in the target containing symlinks to those paths, and symlinks `.venv` in the target to the shared virtual environment directory.
- **Input**:
  - `target_dir`: Root workspace path to initialize (`Path | str | ProfileDirectory`).
- **Output**:
  - Structured dictionary containing:
    - `target_dir`: Resolved absolute path of the target directory.
    - `dot_baa`: Absolute path of the `.baa/` directory.
    - `symlinks`: Dictionary of created symlinks (`log`, `output`, `session`, `config`, `cache`, `venv`, `.venv`).
- **Business Rules**:
  - Stale non-symlink directories inside `.baa/` are renamed to `<name>.stale-<timestamp>-<suffix>` rather than deleted.
- **Edge Cases**:
  - If a symlink in `.baa/` exists but is broken, it is updated to point to the correct XDG target.
  - If `.venv` already resolves to the shared virtual environment directory, no action is taken.
  - A stale non-symlink directory in `.baa/` is renamed aside with a timestamped suffix and logged as a warning.
- **Error Handling**:
  - Raises `ConfigurationError` if `target_dir` is not a valid directory or permissions prevent creation.

### FR-WORKSPACE-002: Workspace Artifact Provisioning

- **Description**: Generates a template `profile.csv` file with mode `0600` if not already present, and updates `.gitignore` to ensure `.baa/`, `.env`, `profile.csv`, `passwords.csv`, and credential outputs are excluded from version control.
- **Input**:
  - `target_dir`: Root workspace path to initialize (`Path | str | ProfileDirectory`).
- **Output**:
  - Structured dictionary containing:
    - `profile_csv_created`: Whether a new template `profile.csv` was created.
    - `gitignore_updated`: Whether `.gitignore` was modified.
- **Business Rules**:
  - `profile.csv` is created with the workspace template and private `0600` permissions.
  - If `.gitignore` does not exist, a new file is created with all required exclusion entries.
  - Existing `.gitignore` entries are preserved; only missing entries are appended.
- **Edge Cases**:
  - Running against an already-provisioned workspace is idempotent — no files are rewritten unnecessarily.
- **Error Handling**:
  - Raises `ConfigurationError` if file writes fail due to permissions.

### FR-WORKSPACE-003: Composite Workspace Initialization

- **Description**: Coordinates symlink/XDG provisioning and artifact provisioning as a single composite entry point, returning a combined summary of all provisioned paths and results.
- **Input**:
  - `target_dir`: Root workspace path to initialize (`Path | str | ProfileDirectory`, defaults to `"."`).
- **Output**:
  - Structured summary dictionary containing:
    - `target_dir`: Resolved absolute path of the target directory.
    - `dot_baa`: Absolute path of the `.baa/` directory.
    - `symlinks`: Dictionary of created symlinks.
    - `xdg`: Dictionary of resolved XDG base directory paths.
    - `profile_csv_created`: Whether a new template `profile.csv` was created.
    - `gitignore_updated`: Whether `.gitignore` was modified.
- **Business Rules**:
  - Delegates to FR-WORKSPACE-001 and FR-WORKSPACE-002 in sequence.
  - Idempotent: safe to run multiple times without corrupting existing configuration.
- **Edge Cases**:
  - Running against an already-provisioned workspace is idempotent — no files are rewritten unnecessarily.
- **Error Handling**:
  - Propagates `ConfigurationError` from the underlying provisioning steps.

## API Contract

### Protocol API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| `provision_symlinks` | `target_dir: Path \| str \| ProfileDirectory` | `dict[str, Any]` with `target_dir`, `dot_baa`, `symlinks` | `ConfigurationError` when the target directory is invalid or unwritable | `workspace.symlinks_provisioned` | Ensure XDG directories exist, create `.baa/` symlinks and `.venv` link |
| `provision_artifacts` | `target_dir: Path \| str \| ProfileDirectory` | `dict[str, Any]` with `profile_csv_created`, `gitignore_updated` | `ConfigurationError` when file writes fail due to permissions | `workspace.artifacts_provisioned` | Create `profile.csv` template and update `.gitignore` |
| `initialize_workspace` | `target_dir: Path \| str \| ProfileDirectory = "."` | `dict[str, Any]` combined summary | `ConfigurationError` when any provisioning step fails | `workspace.initialized` | Composite entry point that sequences symlink and artifact provisioning |

### Aggregate API

| Method | Input | Output | Error | Event | Description |
|--------|-------|--------|-------|-------|-------------|
| `initialize_workspace` | `target_dir: Path \| str \| ProfileDirectory = "."` | `dict[str, Any]` summary of provisioned paths | `ConfigurationError` when the target directory is invalid or unwritable | `workspace.initialized` | Composite entry point that delegates workspace bootstrapping to the injected provisioner |

## Integration Points

| System | Direction | Purpose | Failure mode |
|--------|-----------|---------|--------------|
| XDG base directories (`$XDG_CONFIG_HOME`, `$XDG_DATA_HOME`, `$XDG_STATE_HOME`, `$XDG_CACHE_HOME`) | out | Host all application state under `baa/` subdirectories with private permissions | Directory creation fails on a read-only or unwritable location → `ConfigurationError` raised to the caller |
| Shared filesystem utilities | in | Resolve XDG bases and create private directories/files (`0700`/`0600`) | Underlying permission enforcement fails → error surfaces with diagnostic message |
| CLI surface (`baa init [--dir PATH]`) | in | Invoke workspace provisioning for a target repository directory | Invalid `--dir` argument → `ConfigurationError` reported on the command line |
| Target project repository root | out | Materialise `.baa/` symlinks, `profile.csv`, `.venv` link, and `.gitignore` entries | Existing non-symlink directory blocks a link → the stale directory is renamed aside and a warning is logged |

## Non-functional Requirements

| Metric | Target | Measurement method |
|--------|--------|--------------------|
| XDG directory permission mode | `0700` on every auto-created directory | `stat` mode check on each created directory in the test suite |
| Secret template permission mode | `0600` on `profile.csv` | `stat` mode check on the generated template file |
| Idempotency | Re-running initialization never overwrites an existing `profile.csv` | Repeat provisioning in tests and compare file content hashes |
| Stale directory safety | No directory is ever deleted; stale entries are renamed with a timestamp | Inspect `.baa/` after a conflict and confirm recovery path exists |
| Start-up latency | Workspace bootstrapping completes in under 20 ms | Wall-clock timing of the initialization call in benchmarks |
| Secret exposure prevention | `.baa/`, `.env`, `profile.csv`, `passwords.csv`, and credential outputs listed in `.gitignore` | Grep `.gitignore` entries after provisioning |

## Test Scenarios

- Creates `.baa/` directory with symlinks to XDG defaults (`log`, `output`, `session`, `config`, `cache`, `venv`).
- Enforces mode `0700` on created XDG directories.
- Creates `profile.csv` template with mode `0600` only if missing.
- Appends `.baa/` and secret patterns to `.gitignore` idempotently.
- Safely backs up stale non-symlink directories in `.baa/` with timestamp.
- Re-running initialization leaves an existing `profile.csv` unchanged.
- Symlinks `target_dir/.venv` to the shared virtual environment directory.

## Assumptions & Constraints

- Target directory must be writable by the running user.
- Symlink creation requires appropriate filesystem support.
- When archiving or syncing the workspace, symlinks must not be dereferenced, or user credentials would be copied into the archive.

## Glossary

- **XDG Base Directory**: Specification defining standard Linux locations for user data, configuration, state, and cache.
- **Workspace**: A target repository directory provisioned with `.baa/` shortcuts and credential templates.
- **Stale Directory**: A pre-existing non-symlink directory occupying a symlink slot; it is renamed aside rather than deleted.
