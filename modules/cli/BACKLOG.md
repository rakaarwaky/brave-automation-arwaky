# Backlog — CLI Feature

Open items for the Command-Line Interface feature (`modules/cli`). Each entry
must reference a requirement ID from [FRD.md](FRD.md).

## Current Condition

The CLI routes every `baa` verb to one command handler, renders structured
output, and manages signals, confirmations, and the interactive wizard. See
[FRD.md](FRD.md) for the full contract.

## Backlog

### Open Items

- (none)

### Closed Items

- (none)

## Scenario Evidence

- (none yet)

## Blockers

- (none)

## Dependencies

- Feature aggregates `profile`, `password`, `google`, and `workspace` behind
  their shared contracts.
- `structlog` for structured output and `pydantic` for envelope validation.

## Release Readiness

- (none)

## Deferred

- (none)

## Change Log

- (none)
