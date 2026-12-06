# CONTRIBUTING — Brave Automation Arwaky

## Contribution Overview

Contributions follow one branch per change, ship against the spec docs (PRD/ROADMAP/FRD), and never mix source changes with spec claims: spec documents state what the system should do; status lives in ROADMAP and BACKLOG. A change is ready to merge when the full test suite passes, `ruff` and `lint-arwaky-cli scan` are clean, and the PR description links the requirement IDs it touches.

## Contribution Guidelines

- One branch per task; name it `<task-slug>` (e.g. `nr/kilocode-deviceauth-fix`).
- Never push directly to `main`; open a pull request.
- Docs: update the owning spec doc (PRD/FRD/ROADMAP/BACKLOG) in the same PR as the behaviour it describes.
- Tests: every new behaviour ships with a `unit_`/`contract_` test under `tests/`; live-service tests use the `dogfood_` prefix and skip when the service is unavailable.
- No secrets in the repo; credential files (`profile.csv`, `passwords.csv`) are local artifacts, never committed content.

## Workflow

| Step | Action | Detail |
|------|--------|--------|
| 1 | Branch | `git checkout -b <task-slug>` from `main` |
| 2 | Implement | Follow the FRD spec for the feature, write tests first where behaviour changes |
| 3 | Self-review | `python3 -m pytest tests/ -q`, `python3 -m ruff check modules`, `lint-arwaky-cli scan modules` all clean |
| 4 | Submit PR | Link the FR/PR IDs touched; describe behaviour change and evidence |
| 5 | Review | CI green (lint + test jobs in `ci.yml`); reviewer checks spec/status split |
| 6 | Merge | Squash merge to `main` |

## Commit Convention

| Type | Usage | Example |
|------|-------|---------|
| `feat` | New feature | `feat(9router): add kilocode device-auth flow` |
| `fix` | Bug fix | `fix(9router): target standalone "Add" button` |
| `docs` | Documentation only | `docs: sync spec docs with live source` |
| `test` | Adding/updating tests | `test(password): add OSCrypt v11 round-trip` |
| `refactor` | Code refactor, no behaviour change | `refactor(cli): flatten command dispatch` |
| `chore` | Maintenance, deps, config | `chore: bump playwright` |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](PRD.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](ARCHITECTURE.md) |
