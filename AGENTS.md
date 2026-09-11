# AGENTS.md — Brave Profile & Native Password Manager Automation (`baa` / `brave-automation-arwaky`)

Context file for AI agents working in this repository. Read before editing.

## Project Overview

`baa` (`brave-automation-arwaky`) is a Linux Python CLI that **provisions local Brave profiles** and
**generates native Chromium Password Manager imports** (CSV format) for seamless,
zero-master-password autofill across all profiles.

Two things drive the whole design:

1. **Native Browser Password Management & Safe Provisioning.** It creates and
   registers profiles cleanly into Brave's `Local State` (refusing edits if Brave
   is running unless forced) and generates Chromium-standard password CSV files
   for instant 1-click or native autofill—completely eliminating the need for
   third-party password manager extensions, email OTPs, or master passwords.
2. **Strict XDG Base Directory (v0.8) compliance.** All app state lives under
   `$XDG_*/baa`, created `0700`; secret files are `0600`. This is treated as a
   correctness property and is enforced by the test suite.

- **Language / runtime:** Python `>=3.10`.
- **Key deps:** `structlog`, `pydantic`.
- **Entry point:** console scripts `baa` and `brave-automation-arwaky` → `modules.cli.main:main`.

## Repository Layout

```
modules/
  shared/                 # 1 shared folder: types, constants, errors, fsutil, logger
    FRD.md
    src/                  # constants.py, errors.py, types.py, fsutil.py, logger.py
  profile/                # Feature: Brave profile discovery & provisioning
    FRD.md
    src/                  # discovery.py, guard.py, manager.py
  password/               # Feature: Native Password Manager CSV generation
    FRD.md
    src/                  # exporter.py, importer.py
  browser/                # Feature: Brave browser process & CDP connection
    FRD.md
    src/                  # brave.py
  workspace/              # Feature: Workspace initialization & XDG setup
    FRD.md
    src/                  # provisioner.py
  google/                 # Feature: Google login & logout automation
    FRD.md
    src/                  # login.py, logout.py
  cli/                    # Feature: CLI router and entry point
    FRD.md
    src/                  # main.py
password_manager/         # Consolidated native password CSV (all_passwords.csv)
profile_passwords/        # Per-profile native password CSVs (<name>.csv)
tests/
install.sh                # Standalone XDG install into $XDG_DATA_HOME/baa/venv
pyproject.toml            # Metadata, deps, console scripts, pytest & mypy configs
profile.csv               # Master identity profile CSV (chmod 0600)
```

## Common Commands

```bash
baa --list                         # print discovered Brave profiles
baa init [--dir PATH]              # create .baa/ symlinks, template profile.csv, .gitignore entries
baa profile list [--csv PATH]      # show user-data dir, registered profiles, missing profiles from profile.csv
baa profile ensure [NAMES] [--csv] # create Brave profiles for profile.csv entries (dry-run/--yes supported)
baa password list [--csv PATH]     # list credentials loaded from profile.csv or passwords.csv
baa password generate [--csv PATH] # generate password_manager/all_passwords.csv & profile_passwords/<name>.csv
baa password import [--csv PATH]   # validate and inspect Chromium native password CSV
baa google login [--csv PATH]      # automate Google login for profiles in profile.csv
baa google logout [NAME]           # automate Google logout for target profile
```

## Testing & Quality

```bash
pytest                         # runs all unit tests
mypy modules tests             # type checking
```
