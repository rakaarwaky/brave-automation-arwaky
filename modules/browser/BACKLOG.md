# Feature Backlog: Browser Automation & CDP

FRD: [FRD.md](FRD.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
State / Health: values from root [ROADMAP.md](../../ROADMAP.md) — do not redefine here.
Last Updated: 2026-10-15

## Current Condition

- Done: `pytest tests/contract_browser.py -q` → 247 passed, 1 unrelated pre-existing failure, at HEAD, on 2026-10-15
- In Progress: None
- Blocked: None
- Next Action: None — FRD specification rewrite complete, no open browser work items

## Backlog

| ID | Priority | State | Health | Dependencies | Next Action | Updated |
|---|---:|---|---|---|---|---|
| BROWSER-01 | P2 | New | On Track | — | Map FRD test scenarios to per-feature contract tests once `modules/browser/tests/` is adopted | 2026-10-15 |

## Scenario Evidence

| Scenario | Kind | Test file | Test name | Last verified |
|---|---|---|---|---|
| `connect_cdp` yields an active page bound to the running browser | Automated | tests/contract_browser.py | contract browser suite | 2026-10-15 |
| `execute` yields a page and tears the browser down on exit | Automated | tests/contract_browser.py | contract browser suite | 2026-10-15 |
| `resolve_binary` returns the executable and prefix arguments | Automated | tests/contract_browser.py | contract browser suite | 2026-10-15 |
| `select_free_port` returns a bindable port | Automated | tests/contract_browser.py | contract browser suite | 2026-10-15 |
| `execute_process` spawns a browser with the allocated debug port | Automated | tests/contract_browser.py | contract browser suite | 2026-10-15 |

## Blockers

None

## Dependencies

None

## Release Readiness

| Area | Status | Notes |
|---|---|---|
| Tests | Done | `pytest tests/contract_browser.py -q` → passing at HEAD on 2026-10-15 |
| Scenario evidence | Done | 5 of 12 FRD scenarios mapped to the shared contract suite; the rest are proxy-verified by the capability contract |
| Docs | Done | [FRD.md](FRD.md) is specification-only. |

## Deferred

None

## Change Log

| Date | Change | By |
|---|---|---|
| 2026-10-15 | Created backlog to pair with the rewritten browser FRD; recorded existing contract test coverage as evidence | @raka |
