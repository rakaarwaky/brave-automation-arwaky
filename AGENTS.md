---
trigger: always
description: "{{Project}} operational guide."
---

# brave-automation-arwaky (`baa`)

## Agent Overview

`baa` is a Linux CLI that provisions local Brave browser profiles into Chromium's
`Local State`, generates native Chromium Password Manager CSV imports, and automates
Google login/logout/session persistence across isolated profiles. The pipeline runs
discovery → provisioning → launch → automation → persistence, orchestrated by per-feature
orchestrator agents behind single aggregates, wired in the CLI root container.

## Runtime

| Aspect | Detail |
|--------|--------|
| Language | Python 3.10+ (Linux only; the shared taxonomy raises on other platforms). |
| Environment | system Python 3.12 with `uv` for dependency locking; dev deps `pytest`, `playwright`, `ruff`, `mypy`. |
| Artifacts | logs and sessions under `$XDG_STATE_HOME/baa` and `$XDG_DATA_HOME/baa`; build output under `build/`. Never use `/tmp` for output a reviewer must find. |
| Package Manager | `uv` with committed `uv.lock`; console scripts `baa` and `brave-automation-arwaky` both resolve to `modules.root_baa_entry:main`. |
| Version Probe | `python --version` and `python3 -c "import playwright; print('playwright ok')"`. |
| Setup | `./scripts/install.sh` (creates `.venv`, installs `-e ".[dev]"`, verifies `playwright`). A bare `uv pip install -e .` fails: system Python is PEP 668 externally managed with no `pip`. |
| Activation | `source .venv/bin/activate`; console scripts `baa` and `brave-automation-arwaky` resolve to `modules.root_baa_entry:main`. |

## Project Structure

```text
.
├── AGENTS.md      # this operational guide
├── PRD.md         # product requirements
├── ARCHITECTURE.md# layering and contracts
├── README.md      # usage and install
├── modules/
│   ├── shared/      # taxonomy VOs, constants, errors, contracts, utilities
│   ├── browser/     # Brave process lifecycle and CDP connection feature
│   ├── profile/     # Brave profile provisioning feature
│   ├── password/    # native password manager CSV feature
│   ├── google/      # Google login/logout/session feature
│   ├── workspace/   # workspace initialization feature
│   └── cli/         # argparse surface and CLI root container
└── tests/         # contract, unit, integration, e2e tests
```

## Commands

| Category | Command | Scope | CI Gate |
|----------|---------|-------|---------|
| Test (all) | `python3 -m pytest tests/ -q` | whole suite | ci.yml |
| Test (area) | `python3 -m pytest tests/unit_password_manager.py -q` | one area | ci.yml |
| Test (file) | `python3 -m pytest tests/contract_browser.py -q` | one file | ci.yml |
| Lint | `python3 -m ruff check modules` | style + imports | ci.yml |
| Type Check | `python3 -m mypy modules` | types | ci.yml |
| Arch Scan | `lint-arwaky scan modules` | architecture scanner | ci.yml |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| CONTRIBUTING | Branch, commit, and PR conventions | [CONTRIBUTING.md](CONTRIBUTING.md) |
| ROADMAP | Timeline, phasing, and dependencies | [ROADMAP.md](ROADMAP.md) |
| PRD | Product requirements | [PRD.md](PRD.md) |
| ARCHITECTURE | Layering, contracts, and naming | [ARCHITECTURE.md](ARCHITECTURE.md) |
| README | Usage, install, and quick start | [README.md](README.md) |
| FRD | Per-feature contracts | `modules/<feature>/FRD.md` |
