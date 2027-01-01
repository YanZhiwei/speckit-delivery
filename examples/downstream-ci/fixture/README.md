# Downstream CI fixture

A small runnable downstream project used by the Spec Kit Delivery onboarding
example. `retry.py` exports `retry_delay(attempt: int) -> int`, a one-based
exponential retry delay in seconds.

## Project check

Run from the repository root:

```bash
uv run --no-project --python 3.12 python -B scripts/check.py
```

The check discovers `tests/test_*.py` with Python's standard-library
`unittest` runner, prints the discovered test count, and fails when zero tests
are found. The same command is the Git `pre-commit` hook in
`.githooks/pre-commit` and the CI step in `.github/workflows/check.yml`.

Enable the local hook and keep its executable bit across platforms:

```bash
git config core.hooksPath .githooks
git update-index --chmod=+x .githooks/pre-commit
```

On Unix, `chmod +x .githooks/pre-commit` also updates the executable mode;
verify with `git ls-files -s .githooks/pre-commit` (mode `100755`). Durable
decisions and their rules are indexed in `docs/decisions/README.md`.
