# ADR-0001: Retry delays are in seconds

**Status**: Accepted
**Decision date**: 2027-01-01
**Decision authority**: Fixture maintainer (designated educational owner)

## Context and constraints

`retry.py` exposes `retry_delay(attempt: int) -> int` for positive, one-based
attempt numbers. Callers treat the returned value as a wait duration. Returning
milliseconds instead of seconds would silently change retry behavior without
changing the function signature.

This is an educational fixture record. It demonstrates an Accepted downstream
ADR accepted by the fixture's designated owner for example purposes; it does
not claim or evidence approval by any real product owner or organization.

## Options considered

- Return milliseconds or another unit: rejected because existing callers and
  baseline tests use the current values as seconds, so changing units would
  alter every wait.
- Add a configurable backoff strategy: deferred because no caller needs another
  strategy and the fixture intentionally stays small.
- Keep the existing exponential backoff for positive attempts and document its
  unit as seconds: selected.

## Decision and rationale

`retry_delay` returns delays in seconds. For positive attempts it keeps the
existing exponential backoff: one-based attempt `n` returns
`2 ** (n - 1)` seconds (`1, 2, 4, 8, ...`).

The calculation remains owned by `retry.py` and `retry_delay`. Its public
contract is one-based attempt input and a delay result in seconds; callers own
waiting and this module does not sleep. Implementation details may change while
positive-attempt exponential delays in seconds remain compatible.

Scope: retry timing semantics in this fixture. This record does not decide
validation behavior for non-positive attempts or optional caps; such changes
must preserve this record's positive-attempt seconds contract.

## Consequences and evolution

Keeping the current behavior preserves callers and baseline tests. The accepted
cost is that the signature does not encode the unit, so the documentation,
tests, and this ADR must keep the seconds contract visible. Changes such as
returning milliseconds or changing the positive-attempt progression require a
new or superseding ADR.

| Trigger | Risk | Mitigation / owner | Re-evaluate when |
| --- | --- | --- | --- |
| A change adds or changes the return unit | Silent wait-time change | Baseline tests, review, this ADR; fixture maintainer | Callers need sub-second precision |
| A new strategy changes delay progression | Callers observe unexpected delays | Update tests and ADR together; fixture maintainer | Callers need jitter, linear, or capped backoff |

## Verification

- Baseline behavior: `tests/test_retry.py` covers positive attempts using
  `uv run --no-project --python 3.12 python -B scripts/check.py`.
- Drift check: run the project check on every change and review edits to
  `retry.py`, `tests/test_retry.py`, and public retry documentation against this
  record. New behavior such as rejecting `attempt < 1` or an optional cap must
  keep the positive-attempt seconds contract and add targeted tests.

## Relationships and review

- Depends on: none.
- Related code: `retry.py`, `tests/test_retry.py`, `scripts/check.py`.
- Supersedes: none.
- Review period: review this record whenever retry timing, units, or public
  attempt semantics change; there is no scheduled expiry. The fixture
  maintainer is the designated decision owner for acceptance and lifecycle
  changes.
