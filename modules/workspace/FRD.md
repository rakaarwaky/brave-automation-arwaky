# FRD — Workspace Provisioner Module (`modules/workspace`)

## System Overview

The Workspace module implements repository and workspace environment provisioning (`baa init`), establishing isolated XDG directories, linking local `.baa/` shortcuts, generating private `profile.csv` credential templates, and configuring `.gitignore`.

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

- **Description**: Configures a target repository directory for local development with XDG symlinks, private permission enforcement, `profile.csv` template creation, and `.gitignore` integration.
- **Input**:
  - `target_dir`: Root workspace path to initialize (`Path | str`, defaults to current working directory `"."`).
- **Output**:
  - Structured summary dictionary containing:
    - `target_dir`: Resolved absolute path of the target directory.
    - `dot_baa`: Absolute path of the `.baa/` directory.
    - `symlinks`: Dictionary of created symlinks (`log`, `output`, `session`, `config`, `cache`).
    - `xdg`: Dictionary of resolved XDG base directory paths.
- **Business Rules**:
  - Ensures standard XDG directories (`config`, `data`, `state`, `cache`) exist under `$XDG_*/baa` with mode `0700`.
  - Creates `.baa/` directory in `target_dir` containing relative symlinks pointing to XDG paths.
  - Stale non-symlink directories inside `.baa/` are safely renamed to `<name>.stale-<timestamp>` rather than deleted.
  - Generates a template `profile.csv` file created with mode `0600` if not already present.
  - Updates `.gitignore` to ensure `.baa/`, `.env`, `profile.csv`, `passwords.csv`, and credential outputs are excluded from version control.
  - Idempotent: safe to run multiple times without corrupting existing configuration.
- **Edge Cases**:
  - If a symlink in `.baa/` exists but is broken, it is updated to point to the correct XDG target.
  - If `.gitignore` does not exist, a new `.gitignore` file is created with appropriate exclusion rules.
- **Error Handling**:
  - Raises `ConfigurationError` if `target_dir` is not a valid directory or permissions prevent creation.
  - All errors provide descriptive diagnostic messages.

## API Contract

| Operation | Input | Output | Description |
|-----------|-------|--------|-------------|
| `init_workspace(target_dir)` | `Path \| str` | `dict[str, Any]` | Bootstrap XDG directories, symlinks, profile.csv, and .gitignore |
| `initialize_workspace(target_dir)` | `Path \| str \| ProfileDirectory` | `dict[str, Any]` | Orchestrator entry point for workspace initialization |

## Integration Points

- **Internal**:
  - `modules/shared`: Uses `utility_common_fs` for XDG directory resolution (`resolve_base_dir`) and private directory creation (`ensure_private_dir`).
  - `modules/cli`: Invoked by `baa init [--dir PATH]`.
- **External**:
  - Target project repository root (`.baa/`, `profile.csv`, `.gitignore`).

## Non-functional Requirements (Detailed)

- **Security**:
  - Directory structures are created with mode `0700`.
  - Template `profile.csv` file is created directly with mode `0600`.
  - Secret paths are automatically appended to `.gitignore` to prevent accidental credential commits.
- **Idempotency & Safety**:
  - Re-running `baa init` never overwrites existing `profile.csv` credentials.
  - Stale directories are backed up with timestamps, preventing data loss.
- **Performance**:
  - Workspace bootstrapping completes in `< 20ms`.

## Test Scenarios / QA Checklist

- [x] Creates `.baa/` directory with symlinks to XDG defaults (`log`, `output`, `session`, `config`, `cache`).
- [x] Enforces mode `0700` on created XDG directories.
- [x] Creates `profile.csv` template with mode `0600` only if missing.
- [x] Appends `.baa/` and secret patterns to `.gitignore` idempotently.
- [x] Safely backs up stale non-symlink directories in `.baa/` with timestamp.

## Assumptions & Constraints

- Target directory must be writable by the running user.
- Symlink creation requires appropriate filesystem support.

## Glossary

- **XDG Base Directory**: Specification defining standard Linux locations for user data, configuration, state, and cache.
- **`.baa/` Shortcuts**: Convenient local repository symlinks pointing to global `$XDG_*` application paths.

## Reference

- PRD: [PRD.md](../PRD.md)
