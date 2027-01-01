# Architecture decisions

This fixture owns durable decisions under `docs/decisions/`. Only Git-tracked
records in this directory are governing decisions.

## Index

| ADR | Title | Status | Decision date | Authority |
| --- | --- | --- | --- | --- |
| [0001](0001-retry-delays-in-seconds.md) | Retry delays are in seconds | Accepted | 2027-01-01 | Fixture maintainer (designated educational owner) |

## Rules

- Use `NNNN-<slug>.md` with a stable, never-reused number. Do not rewrite the
  history of an Accepted record.
- New records start as `Proposed`. The designated fixture maintainer is the
  decision owner; only that owner may accept, supersede, or retire a record,
  recording approver, date, and evidence.
- Replacing a decision creates a new ADR with `Supersedes` / `Superseded by`
  links and updates this index in the same change.
- Final records must stand alone without ignored `specs/` or `.specify/bugs/`
  paths, task IDs, or session history.
- Update this index whenever an ADR is added, accepted, superseded, or retired.
