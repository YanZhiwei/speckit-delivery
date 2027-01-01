# Close out one downstream change

## Default closeout in your repository

Invoke official Spec Kit commands directly in the active host and close out the
change through your repository's existing Git integration process.

1. Use the official path matching the request: official Specify → Clarify (when
   needed) → Plan → Tasks → Implement for new behavior; official Bug Assess → Fix
   → Test on demand for defects; or a direct edit with affected project checks
   for small bounded changes. Optional Ralph can replace Implement on real native
   tasks with Story checks and local commits. Durable decisions use the ADR
   lifecycle; Harness init/sync stay setup operations.
2. Verify the actual change with the project's tests, hooks, Ruff/pre-commit, and
   CI. Standalone Review, Quality, Standards, Simplify, and Docs Sync remain
   explicit opt-in capabilities; normal delivery requires no custom Review report
   or ready-for-PR artifact, and project PR/MR review remains the default review
   record when those capabilities are not invoked.
3. Publish the change under the required authorization and use one PR, MR, or
   existing integration record. Add the checks actually performed and their
   results. For a defect, report the reproduction, repair, and regression results
   in that change record; under the default `ephemeral` policy the official
   `.specify/bugs/<slug>/` reports remain local during work, are not deleted
   automatically, and are not required in the PR/MR. Long-term design truth
   belongs in approved ADR changes (not every defect requires an ADR, and ADRs are
   not the only evidence), project rules in the Constitution, public behavior in
   docs, and regression in tests. Before local reports are cleaned up, translate
   any actual impacted ADR explanation or decision through the existing Decision
   lifecycle and project authority; proposals and acceptance are not automatic.
   Include approved ADR changes with the implementation on that branch. Keep links
   shareable: change records, ADRs, and docs must not depend on ignored
   `.specify/bugs/`, `specs/`, or other local paths or logs. Resume and
   cross-worktree work need the same local reports or an approved transfer.
4. Run the downstream project's existing CI and verify its results for the
   actual change. If CI or an explicit review has not run yet, report it as
   pending or unrun rather than claiming it passed. Link the CI result and record
   the merge or close outcome in the same change record. If the change is
   materially updated, rerun affected checks and any explicit review before
   updating the open change. When history is rewritten on merge, use the host's
   observed result or the project's integration record to identify the merged
   revision.

A PR or MR description can use this form. Replace each example value with facts
from the change and the repository. For a skipped or unexecuted check, include
its reason and remaining impact.

```markdown
## Change and acceptance

<Behavior delivered and the approved scope>

| Acceptance criterion | Check actually performed | Result and evidence |
| --- | --- | --- |
| <Observable criterion> | <Command or procedure, with working directory> | <Result and a shareable reference, if available> |

## Local verification

<Actual local verification summary for this change, including any explicit
standalone Review that ran and changed ADR paths>

## Repository checks and outcome

<At publication, report the observed CI state or pending. Update this same
change record with the actual check result and integration outcome.>
```

The optional GitHub-specific `speckit.delivery.pr-status` helper is read-only
observation. For any other host, use its existing CI and review record. The
read-only `delivery_check.py` helper only inventories ADRs (`sync-adr`); it does
not validate reports or candidates and does not claim remote CI or review passed
when unrun. CI and integration are established by the downstream repository.

## Try the onboarding example

[`fixture/`](fixture/) is a standalone Python repository you can copy to a
scratch directory. Initialize Spec Kit in the copy. The example's GitHub
Actions workflow lives inside the fixture and applies to the copied repository.

### 1. Copy it into a disposable repository

Copy all fixture files, including hidden `.githooks/` and `.github/`, into an
empty directory, then make the baseline commit. The commands below use Bash,
including Git Bash on Windows. Install the Spec Kit CLI and active host
integration in that copy as described in
[Quick SD Configuration](../../QUICK-CONFIGURATION.md).

```bash
mkdir /tmp/speckit-retry
cp -R /path/to/speckit-delivery/examples/downstream-ci/fixture/. /tmp/speckit-retry/
cd /tmp/speckit-retry
git init -b main
git add -A
git update-index --chmod=+x .githooks/pre-commit
git commit -m "chore: import retry fixture"
```

Git records executable permission in the index. `git update-index --chmod=+x`
sets it on Windows, macOS, and Linux; on Unix, `chmod +x .githooks/pre-commit`
also updates the file mode. Verify `git ls-files -s .githooks/pre-commit` shows
`100755`. The fixture `.gitattributes` keeps the hook LF on checkout.

Install Delivery and Decision as the core Harness, plus optional Ralph when
Story execution is wanted. Use the local paths or the version-pinned package
from Quick SD Configuration; do not copy `.specify/` from another project.

```bash
specify extension add --dev /path/to/speckit-delivery/extensions/delivery
specify extension add --dev /path/to/speckit-delivery/extensions/decision
# Optional:
specify extension add --dev /path/to/speckit-delivery/extensions/ralph
```

### 2. Reconcile existing rules and choose the policy

Run `speckit.delivery.init` for the disposable project and review its single
setup proposal. Existing rules are reconciled with Delivery, Decision, and
optional Ralph rather than replaced:

- Preserve the fixture `README.md`, `AGENTS.md`, `docs/decisions/README.md`
  rules, and Accepted `docs/decisions/0001-retry-delays-in-seconds.md`. Keep
  existing paths, wording, and decision history; add only missing governance
  sections and links from verified project facts.
- Wire `docs/decisions` as the Delivery and Decision ADR root and `AGENTS.md` as
  a context file. Keep ADRs and their index Git-tracked; do not create a second
  decision directory.
- Record the project check exactly as
  `uv run --no-project --python 3.12 python -B scripts/check.py` from the
  repository root. The fixture hook and CI sample already invoke this line.
- Choose the artifact policy explicitly in the Init review instead of accepting
  it silently: `artifact_policy=ephemeral` keeps `specs/`, `.specify/bugs/`,
  and `.specify/delivery/` local and ignored; `artifact_policy=tracked` allows
  shared native planning and official Bug reports in Git. If Ralph is
  installed, align its artifact policy with Delivery. Review and apply the
  matching `delivery_git_policy.py` `.gitignore` and `.gitattributes` rules
  without untracking existing files.
- Preserve the project-owned check, Git hook, and CI definitions. If governance
  already exists, run `speckit.delivery.sync mode=check target=all` first and
  `mode=apply` only for approved repairs. Do not include optional Quality or
  Docs Sync setup unless explicitly adopted.

Approve and apply the reviewed setup, then commit the tracked setup and
governance paths through normal Git flow.

### 3. Enable the hook and observe failing → passing

Enable the fixture hook in the disposable repository and verify its mode:

```bash
git config core.hooksPath .githooks
git update-index --chmod=+x .githooks/pre-commit
git ls-files -s .githooks/pre-commit
```

A fresh clone needs its own `core.hooksPath` setting. Linked worktrees share
repository config in this fixture. In either case, check the effective path
with `git rev-parse --git-path hooks/pre-commit`. On Unix the tracked `100755`
mode is restored by checkout. Use `chmod +x .githooks/pre-commit` if a copy lost
it and keep the index mode with `git update-index --chmod=+x` on Windows.

Run the baseline project check directly:

```bash
uv run --no-project --python 3.12 python -B scripts/check.py
```

The script uses Python standard-library `unittest` discovery, prints the test
count, and exits nonzero when zero tests are discovered.

Now exercise the real Git hook. Introduce a defect in `retry.py`, for example
change `return 2 ** (attempt - 1)` to `return 2 ** attempt`, stage it, and
commit:

```bash
git add retry.py
git commit -m "test: observe hook failure"
```

The hook runs the exact project check, rejects the commit with failing test
output, and `git log -1` remains unchanged. Restore the original
`return 2 ** (attempt - 1)` line and stage its removal from the failed change,
then make a real change to observe a passing hook commit. For example, add this
baseline-passing test to `tests/test_retry.py`, stage it, and commit:

```python
    def test_fifth_attempt_waits_sixteen_seconds(self) -> None:
        self.assertEqual(retry_delay(5), 16)
```

```bash
git add retry.py
git add tests/test_retry.py
git commit -m "test: observe hook pass"
```

The same hook command passes and creates the commit. Use any real authorized
change in place of the example test when exercising an actual task. Do not use
`git commit --no-verify` as evidence; if a hook is bypassed, rerun the project
check on the final contents and report the actual result. If tests are moved
aside or removed, the same check must fail with zero discovered tests.

### 4. Verify the clean checkout and local/CI parity

The exact same line is used by `.githooks/pre-commit` and the copied project's
standalone CI sample `.github/workflows/check.yml`:

```text
uv run --no-project --python 3.12 python -B scripts/check.py
```

Create a clean checkout of the committed state and rerun that exact command:

```bash
git clone /tmp/speckit-retry /tmp/speckit-retry-clean
cd /tmp/speckit-retry-clean
uv run --no-project --python 3.12 python -B scripts/check.py
```

Verify tracked governance and ADRs are present, and that local-only state is
absent under `ephemeral` (or committed under `tracked` when needed for
handoff). Re-enable `core.hooksPath` if you want to exercise the hook in the
clone. A clean checkout does not receive uncommitted local reports; see the
continuation recipes below.

The copied project's CI workflow runs the same command after checkout and `uv`.
Actual CI exists only when that workflow executes on the repository's provider.
Record a CI check as required only when the provider actually shows
required-check or branch-protection enforcement, and record passing or observed
results only from actual provider runs. If CI has not run, report it as pending
or unrun. A green local run does not claim remote CI ran, and a green workflow
does not establish branch protection or required-check enforcement. Close the example change through the
Default closeout above using the PR/MR description form above, recording the
actual hook, local check, and CI results.

## Continuation and recovery recipes

Use a separate fixture copy for each policy and choose the policy before
creating the Feature. To resume in another checkout, keep the same Feature
scope and explicitly select the continuation branch. Verify
`git status --short --branch` and `git rev-parse HEAD`, then resume from the
earliest unverified native stage.

### Tracked policy: positive recovery with `git worktree add`

Under `tracked`, native planning files under `specs/` are committed and visible
from Git in another worktree. To continue `specs/001-retry-change` on an
explicitly selected branch:

```bash
git worktree add ../speckit-retry-continuation -b example/retry-continuation
cd ../speckit-retry-continuation
git status --short --branch
git rev-parse HEAD
```

Confirm `specs/001-retry-change/spec.md`, `plan.md`, and `tasks.md` are present
and belong to the same Feature. Restore installed host entries from the pinned
source if needed, then start a fresh host session. For a partially completed
Ralph run, verify the completed Task against its Git commit and identify the
next unchecked Task. Select Ralph for that exact Feature and current branch,
with explicit local-commit authorization. Use
`speckit.ralph.run feature_dir=specs/001-retry-change` and check that it resumes
only the outstanding work, runs the project check, and invokes the configured
Git Hook for a commit. A new branch and a prior commit establish the work's
starting point. The user's scope and authorization govern the continuation.

### Ephemeral policy: negative recovery without local transfer

Under `ephemeral`, `specs/` and `.specify/bugs/` are local and ignored, so a new
worktree does not receive them:

```bash
git worktree add ../speckit-retry-ephemeral -b example/ephemeral-retry
cd ../speckit-retry-ephemeral
ls specs/001-retry-change
```

In the receiving host, run the read-only check:

```text
speckit.delivery.implement-check owner=ralph feature_dir=specs/001-retry-change
```

Without the native files, expect `IMPLEMENTATION_CHECK: blocked` and the exact
missing paths. Compare source
files, index and HEAD before and after. Resume in the original worktree or
transfer the original reports with explicit authorization. Keep durable links
in tracked ADRs, tests, docs and the change record.
