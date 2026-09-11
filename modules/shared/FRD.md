# FRD — Shared Foundation Module (`modules/shared`)

## System Overview

The Shared Foundation module provides the foundational primitives, type models, XDG directory resolution, structured logging, error hierarchies, and permission-hardened filesystem helpers required across all `baa` feature modules.

```text
┌────────────────────────────────────────────────────────┐
│                     modules/shared                     │
├─────────────┬─────────────┬──────────────┬─────────────┤
│  constants  │   fsutil    │    logger    │   errors    │
│  (XDG v0.8) │ (0700/0600) │ (structlog)  │ (hierarchy) │
└─────────────┴─────────────┴──────────────┴─────────────┘
```

## Functional Requirements

### FR-001: Strict XDG Base Directory Resolution

- **Description**: Resolves application base directories strictly adhering to the Linux XDG Base Directory Specification (v0.8).
- **Input**: Environment variable name (`XDG_DATA_HOME`, `XDG_CONFIG_HOME`, `XDG_STATE_HOME`, `XDG_CACHE_HOME`), optional environment mapping.
- **Output**: Absolute `pathlib.Path` pointing to the vendor subdirectory (`baa/`).
- **Business Rules**:
  - Unset or empty environment variable falls back to platform default.
  - Relative paths emit a `RuntimeWarning` and fall back to platform default.
  - Absolute paths are canonicalized via `Path.resolve()` to prevent directory traversal (`..`).
  - Returns vendor directory `baa/` unless `vendor=False`.
- **Edge Cases**: Non-expanded `~` literals in environment variables are rejected with a warning.
- **Error Handling**: Graceful fallback to default OS user directories.

### FR-002: Umask-Independent Permission Enforcement & Atomic I/O

- **Description**: Ensures directories are created with `0700` and files with `0600` permissions regardless of the system umask, with crash-safe atomic operations.
- **Input**: Target `pathlib.Path`, string content, or source `Path`.
- **Output**: Path with verified private permissions (`0700` for dir, `0600` for files).
- **Business Rules**:
  - Created directories and new parent directories are created with `mode=0700` and tightened to `0700`.
  - Secret files created via `write_private_text` use a temporary file created mode `0600` and committed atomically via `os.replace` to prevent torn reads/writes.
  - File copying via `copy_private_file` streams in 64KB chunks to prevent RAM exhaustion and applies `O_NOFOLLOW` to prevent symlink traversal attacks.
- **Edge Cases**: Permission operations are enforced via strict POSIX chmod on Linux.
- **Error Handling**: Non-fatal directory and file permission failures emit structured warnings rather than silently swallowing errors.

### FR-003: Structured Observability & Sensitive Data Redaction

- **Description**: Enterprise structlog pipeline with dual output: formatted console output and persistent rotating file logging.
- **Business Rules**:
  - Console renderer respects `NO_COLOR` / `FORCE_COLOR` environment variables.
  - File logging writes to `$XDG_STATE_HOME/baa/log/app.log` using a rotating handler (max 5MB, 3 backups) opened with mode `0600`.
  - Sensitive key-value pairs (`password`, `token`, `secret`, `key`) are automatically redacted in structured event logs.
  - File logging can be completely disabled via `BAA_NO_FILE_LOG=1`.
  - Log level is configurable via `BAA_LOG_LEVEL` (default: `INFO`).

## API Contract

| Operation | Input | Output | Description |
|-----------|-------|--------|-------------|
| `resolve_base_dir(env_var, environ, vendor)` | `str`, `Mapping[str, str]`, `bool` | `Path` | Resolve XDG base path strictly with canonicalization |
| `ensure_private_dir(path)` | `Path` | `Path` | Ensure path exists with `0700` mode |
| `ensure_private_file(path)` | `Path` | `None` | Tighten file mode to `0600` |
| `write_private_text(path, content)` | `Path`, `str` | `Path` | Atomically write text with `0600` mode (tempfile + `os.replace`) |
| `copy_private_file(src, dst)` | `Path`, `Path` | `Path` | Stream copy with destination forced to `0600` and `O_NOFOLLOW` |
| `setup_logger(name)` | `str` | `BoundLogger` | Initialize structlog with console & lazy rotating file handler |

## Integration Points

- **Internal**: Imported by `profile`, `password`, `browser`, `workspace`, and `cli`.

## Non-functional Requirements (Detailed)

- **Performance**: Base directories resolved in `< 1ms` at import time. Chunked file streaming maintains constant memory footprint.
- **Security**: Strict POSIX file mask enforcement (`0700`/`0600`), `O_NOFOLLOW` symlink defense, atomic file replacement, and automatic credential scrubbing.

## Test Scenarios / QA Checklist

- [x] Resolving absolute custom XDG paths returns custom path + `baa` (`tests/acceptance_xdg_compliance.py`).
- [x] Relative paths emit warning and fall back to standard home directories (`tests/acceptance_xdg_compliance.py`).
- [x] Directory creation sets `stat().st_mode & 0o777 == 0o700` (`tests/acceptance_xdg_compliance.py`).
- [x] File writes set `stat().st_mode & 0o777 == 0o600` (`tests/acceptance_xdg_compliance.py`).
- [x] Atomic write replaces destination without leaving temporary artifacts (`tests/acceptance_xdg_compliance.py`).
- [x] Directory discovery respects priority order (`tests/contract_workspace.py`).
- [x] `Local State` parsing extracts profiles reliably without corruption.
- [x] `Local State` file updates use atomic replacement with backup fallback.
- [x] Socket check correctly detects running Brave instances.
- [x] Environment-variable credential fallback functions correctly.
- [x] CLI `--dir` correctly initializes workspace structure.
- [x] CLI subcommands route and execute cleanly (`tests/unit_cli_commands.py`).

## References

- Implementation: [modules/shared/src/utility_common_fs.py](src/utility_common_fs.py)
- Test Suite: [acceptance_xdg_compliance.py](../../tests/acceptance_xdg_compliance.py)
