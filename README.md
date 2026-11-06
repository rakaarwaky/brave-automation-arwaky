# Brave-Automation-Arwaky (baa)

## Project Overview

`baa` is a Linux CLI to provision local Brave browser profiles and generate native Chromium Password Manager CSVs for zero-master-password autofill. It provisions profiles into Chromium's `Local State` and automates Google login/logout/session persistence across isolated profiles, all driven by CSV input (`profile.csv` / `passwords.csv`) and XDG-compliant state.

## Prerequisites

- **Python**: `>= 3.10`
- **Brave Browser**: Native, Flatpak, or Snap installation
- **Operating System**: Linux

## Quick Start

| Step | Action | Command |
|------|--------|---------|
| 1 | Clone repository | `git clone https://github.com/rakaarwaky/brave-automation-arwaky.git && cd brave-automation-arwaky` |
| 2 | Install editable package | `uv pip install -e .` |
| 3 | Initialize workspace | `baa init` |
| 4 | Configure credentials | Edit `profile.csv` and `passwords.csv` |
| 5 | List profiles | `baa profile list` |
| 6 | Ensure profiles | `baa profile ensure [NAMES] [--csv FILE]` |
| 7 | Generate password CSV | `baa password generate [--csv FILE]` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| AGENTS | Agent operational guide (runtime, structure, commands) | [AGENTS.md](AGENTS.md) |
| PRD | Product requirements | [PRD.md](PRD.md) |
| ARCHITECTURE | Layering, contracts, and naming | [ARCHITECTURE.md](ARCHITECTURE.md) |
