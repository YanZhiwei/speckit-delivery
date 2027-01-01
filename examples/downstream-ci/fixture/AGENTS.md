# Fixture agent instructions

This is a standalone example repository. Keep changes small and preserve the
behavior of existing calls to `retry_delay(attempt)`.

- Project check, run from the repository root:
  `uv run --no-project --python 3.12 python -B scripts/check.py`
- ADR index and rules: `docs/decisions/README.md`. Read
  `docs/decisions/0001-retry-delays-in-seconds.md` before changing retry
  timing or units.
- Accepted decisions and actual verification constrain changes. Report only
  checks and CI that actually ran.
