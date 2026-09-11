# FRD — Workspace Provisioner Module (`modules/workspace`)

## System Overview

The Workspace module implements repository and workspace environment provisioning (`bwc init`), establishing isolated XDG directories, linking local `.bwc/` shortcuts, generating private `.env` credential templates, and configuring `.gitignore`.

The module follows the **1 FR = 1 Capability** design, where each Functional Requirement declares what a specific capability can do:

```text
┌────────────────────────────────────────────────────────┐
│                   modules/workspace                    │
├────────────────────────────────────────────────────────┤
│  Agent Orchestrator: agent_workspace_orchestrator.py   │
│  DI Container:       root_workspace_container.py       │
├────────────────────────────────────────────────────────┤
│  FR-001: Workspace Initialization Capability           │
│          (capabilities_workspace_provisioner.py)      │
└────────────────────────────────────────────────────────┘
```

## Functional Requirements

### FR-001: Workspace Initialization & Environment Provisioning

- **Description**: Configures a target repository directory for local development with XDG symlinks, private permission enforcement, `.env` template creation, and `.gitignore` integration.
- **Input**:
  - `target_dir`: Root workspace path to initialize (`Path | str`, defaults to current working directory `"."`).
- **Output**:
  - Structured summary dictionary containing:
    - `target_dir`: Resolved absolute path of the target directory.
    - `bwc_dir`: Absolute path of the `.bwc/` directory.
    - `symlinks_created`: List of created symlink shortcut names (`log`, `output`, `session`, `config`, `cache`).
    - `env_file`: Path to `.env` file and creation status (`created`, `exists`).
    - `gitignore_updated`: `bool` indicating whether `.gitignore` was modified.
- **Business Rules**:
  - Ensures standard XDG directories (`config`, `data`, `state`, `cache`) exist under `$XDG_*/bwc` with mode `0700`.
  - Creates `.bwc/` directory in `target_dir` containing relative symlinks pointing to XDG paths.
  - Stale non-symlink directories inside `.bwc/` are safely renamed to `<name>.stale-<timestamp>` rather than deleted.
  - Generates a template `.env` file created with mode `0600` if not already present.
  - Updates `.gitignore` to ensure `.bwc/`, `.env`, and credential outputs are excluded from version control.
  - Idempotent: safe to run multiple times without corrupting existing configuration.
- **Edge Cases**:
  - If a symlink in `.bwc/` exists but is broken, it is updated to point to the correct XDG target.
  - If `.gitignore` does not exist, a new `.gitignore` file is created with appropriate exclusion rules.
- **Error Handling**:
  - Raises `ConfigurationError` if `target_dir` is not a valid directory or permissions prevent creation.
  - All errors provide descriptive diagnostic messages.

## API Contract

| Operation | Input | Output | Description |
|-----------|-------|--------|-------------|
| `init_workspace(target_dir)` | `Path \| str` | `dict[str, Any]` | Bootstrap XDG directories, symlinks, .env, and .gitignore |
| `initialize_workspace(target_dir)` | `Path \| str \| ProfileDirectory` | `dict[str, Any]` | Orchestrator entry point for workspace initialization |

## Integration Points

- **Internal**:
  - `modules/shared`: Uses `utility_common_fs` for XDG directory resolution (`resolve_base_dir`) and private directory creation (`ensure_private_dir`).
  - `modules/cli`: Invoked by `bwc init [--dir PATH]`.
- **External**:
  - Target project repository root (`.bwc/`, `.env`, `.gitignore`).

## Non-functional Requirements (Detailed)

- **Security**:
  - Directory structures are created with mode `0700`.
  - Template `.env` file is created directly with mode `0600`.
  - Secret paths are automatically appended to `.gitignore` to prevent accidental credential commits.
- **Idempotency & Safety**:
  - Re-running `bwc init` never overwrites existing `.env` credentials.
  - Stale directories are backed up with timestamps, preventing data loss.
- **Performance**:
  - Workspace bootstrapping completes in `< 20ms`.

## Test Scenarios / QA Checklist

- [x] Creates `.bwc/` directory with symlinks to XDG defaults (`log`, `output`, `session`, `config`, `cache`).
- [x] Enforces mode `0700` on created XDG directories.
- [x] Creates `.env` template with mode `0600` only if missing.
- [x] Appends `.bwc/` and secret patterns to `.gitignore` idempotently.
- [x] Safely backs up stale non-symlink directories in `.bwc/` with timestamp.

## Assumptions & Constraints

- Target directory must be writable by the running user.
- Symlink creation requires appropriate filesystem support.

## Glossary

- **XDG Base Directory**: Specification defining standard Linux locations for user data, configuration, state, and cache.
- **`.bwc/` Shortcuts**: Convenient local repository symlinks pointing to global `$XDG_*` application paths.

## Reference

- PRD: [PRD.md](../PRD.md)
