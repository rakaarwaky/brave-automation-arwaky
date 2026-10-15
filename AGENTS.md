---
trigger: always
description: "{{Project}} operational guide."
---

# brave-automation-arwaky (`baa`)

## Runtime

- Language: Python 3.10+ (Linux only; the shared taxonomy raises on other platforms).
- Environment: system Python 3.12 with `uv` for dependency locking; dev deps `pytest`, `playwright`, `ruff`, `mypy`.
- Artifacts: logs and sessions under `$XDG_STATE_HOME/baa` and `$XDG_DATA_HOME/baa`; build output under `build/`. Never use `/tmp` for output a reviewer must find.
- Package manager: `uv` with committed `uv.lock`; console scripts `baa` and `brave-automation-arwaky` both resolve to `modules.root_baa_entry:main`.

```bash
python --version
python3 -c "import playwright; print('playwright ok')"
```

## Project Quick Facts

INPUT = `profile.csv` / `passwords.csv` carrying profile names, usernames, and passwords, plus the local Brave user-data directory.
OUTPUT = provisioned Brave profiles registered in `Local State`, `passwords.csv` imports for the native Chromium Password Manager, and Google session cookies under `$XDG_DATA_HOME/baa/session`.
XDG = all state under `$XDG_*/baa`, directories `0700`, secret files `0600`, enforced by the test suite.

## Pipeline

CSV credentials → profile provisioning → browser launch (CDP) → Google login / password import → session persistence.
`discovery` → `provisioning` → `launch` → `automation` → `persistence`
orchestrated by per-feature orchestrator agents, each behind a single aggregate, wired in the CLI root container.

## Project Structure

```
baa/
  AGENTS.md      # this operational guide
  PRD.md         # product requirements
  ARCHITECTURE.md# layering and contracts
  README.md      # usage and install
  modules/
    shared/      # taxonomy VOs, constants, errors, contracts, utilities
    browser/     # Brave process lifecycle and CDP connection feature
    profile/     # Brave profile provisioning feature
    password/    # native password manager CSV feature
    google/      # Google login/logout/session feature
    workspace/   # workspace initialization feature
    cli/         # argparse surface and CLI root container
  tests/         # contract, unit, integration, e2e tests
```

## Commands

Every command must match the exact CI gate.

```bash
# Tests
python3 -m pytest tests/ -q                          # whole suite
python3 -m pytest tests/unit_password_manager.py -q  # one area
python3 -m pytest tests/contract_browser.py -q       # one file
# Lint / types / architecture
python3 -m ruff check modules                        # style + imports
python3 -m mypy modules                              # types
lint-arwaky scan modules                             # architecture scanner
```

## Related Documents

- [PRD.md](PRD.md): what the product must do.
- [ARCHITECTURE.md](ARCHITECTURE.md): layering, contracts, and naming.
- [README.md](README.md): usage, install, and quick start.
- `modules/<feature>/FRD.md`: per-feature contracts.

---
