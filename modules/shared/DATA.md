# DATA — Shared Kernel

## Reference

- PRD: [PRD.md](../../PRD.md)
- Backlog: [BACKLOG.md](BACKLOG.md)

## Data Overview

The shared kernel is the single home for every data shape, constant, error, and
stateless helper that more than one feature reads or writes. Feature
orchestrators and capabilities import these shapes instead of defining their
own; the CLI surface and MCP entry points pass them across layer boundaries.
This file describes the conceptual shapes the kernel manages and who consumes
them, without naming source files that will move on refactor.

## Data Domain

| ID | Field | Type | Description |
|---|---|---|---|
| DO-001 | `ProfileName` | vo | A validated Brave profile display name; the key across every credential and provisioning shape. |
| DO-002 | `ProfileDirectory` | vo | The resolved on-disk user-data directory a profile materializes into. |
| DO-003 | `ProfileCreds` | entity | One profile's credentials (username, password, optional TOTP + URL) as loaded from a CSV. |
| DO-004 | `ProfileOutcome` | entity | The result of a provisioning operation for one profile (status: exists / created / would-create). |
| DO-005 | `SyncOutcome` | event | The result of joining a profile to a Brave Sync chain. |
| DO-006 | `PortNumber` | vo | A validated TCP port (0–65535) allocated to a CDP debugging endpoint. |
| DO-007 | `ProfileCount` | vo | A non-negative count of profiles, carried instead of a bare `int` across boundaries. |
| DO-008 | `GoogleRequest` / `GoogleResponse` | request/response | The single entry-point envelope for the Google feature's login / logout / session operations. |
| DO-009 | `PasswordRequest` / `PasswordResponse` | request/response | The single entry-point envelope for the password feature's export / list / import / reset operations. |
| DO-010 | `ProfileRequest` / `ProfileResponse` | request/response | The single entry-point envelope for the profile feature's list / ensure / import / export / reset / sync operations. |
| DO-011 | `ErrorMessage` / `ErrorCode` / `ErrorHint` | entity | Structured error payload carried by the shared exception hierarchy. |
| DO-012 | XDG path constants | constant | The `$XDG_*/baa` base directories (data, config, state, cache, venv, log) every feature resolves against. |

## Assumptions & Constraints

- **Linux-only.** The XDG constant module raises at import on non-Linux
  platforms, so every consumer inherits that platform constraint.
- **Secrets stay off the contract.** Password material travels inside
  credential entities and is redacted in logs; the kernel never logs
  credential values.
- **Stateless kernel.** Shared files carry no I/O; they define shapes,
  constants, errors, and pure helpers only, so they can be imported by any
  layer without a dependency cycle.
- **Contracts expose one `execute()` entry point.** Feature request/response
  envelopes keep heterogeneous operations behind a single dispatch rather
  than one method per verb.

---
