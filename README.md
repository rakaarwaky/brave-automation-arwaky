# Brave-Automation-Arwaky (baa)

## Project Overview

`baa` is a Linux CLI to provision local Brave browser profiles and generate native Chromium Password Manager CSVs for zero-master-password autofill. It provisions profiles into Chromium's `Local State`, automates Google login/logout/session persistence across isolated profiles, drives 9router provider connections (Antigravity, Kilo Code, Cline), and exposes per-profile CDP automation primitives — all driven by CSV input (`profile.csv` / `passwords.csv`) and XDG-compliant state.

## Prerequisites

- **Python**: `>= 3.10`
- **uv**: for dependency locking (`uv` on `PATH`)
- **Brave Browser**: Native, Flatpak, or Snap installation
- **Operating System**: Linux

## Quick Start

| Step | Action | Command |
|------|--------|---------|
| 1 | Clone repository | `git clone https://github.com/rakaarwaky/brave-automation-arwaky.git && cd brave-automation-arwaky` |
| 2 | Install into project venv | `./scripts/install.sh` |
| 3 | Activate environment | `source .venv/bin/activate` |
| 4 | Initialize workspace | `baa init` |
| 5 | Configure credentials | Edit `profile.csv` and `passwords.csv` |
| 6 | List profiles | `baa profile list` |
| 7 | Ensure profiles | `baa profile ensure [NAMES] [--csv FILE]` |
| 8 | Generate password CSV | `baa password generate [--csv FILE]` |

`scripts/install.sh` creates `.venv`, installs the package plus dev dependencies,
and verifies `playwright` imports. A bare `uv pip install -e .` fails on distro
Python: the system interpreter is PEP 668 externally managed and ships without
`pip`. Activate `.venv` before running `baa`, `pytest`, `ruff`, or `mypy`.

Command families: `baa profile {list,ensure,import,export,reset,rename,reconcile,sync}`, `baa password {list,generate,export,import,reset}`, `baa google {login,logout,session}`, `baa nr {agy,kilocode,cline}`, `baa browser {exec,screenshot}`, plus `baa init` and `baa interactive`. Run `baa --help` for the full surface.

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| AGENTS | Agent operational guide (runtime, structure, commands) | [AGENTS.md](AGENTS.md) |
| PRD | Product requirements | [PRD.md](PRD.md) |
| ARCHITECTURE | Layering, contracts, and naming | [ARCHITECTURE.md](ARCHITECTURE.md) |
| CONTRIBUTING | Branch, commit, and PR conventions | [CONTRIBUTING.md](CONTRIBUTING.md) |
| ROADMAP | What ships next, in order | [ROADMAP.md](ROADMAP.md) |
