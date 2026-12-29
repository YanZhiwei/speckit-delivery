# Live-host Smoke records

These records are evidence of real host execution. Installation checks,
deterministic Workflow tests, and fake consumers do not fill this directory with
a passing result.

The scenario values `lightweight`, `bugfix`, `feature`, and `resume-repair` are
stable record labels for the project and native command paths in the
[live-host smoke protocol](../README.md#live-host-smoke-protocol): a bounded
direct edit, official Bug Assess/Fix/Test, official Specify/Clarify/Plan/Tasks/
Implement (optionally with standalone Ralph replacing Implement), and interrupted
or repaired work resumed in a fresh context. They do not name installed SD
workflows; only the retained Performance Audit workflow is shipped as a native
Workflow. `scripts/validate_smoke_record.py` owns the accepted scenario list.

Create a record before a run:

```text
python scripts/validate_smoke_record.py init \
  --file evals/smoke-records/<host>-<scenario>.json \
  --record-id <host>-<scenario>-<date> \
  --host <codex|claude|opencode|copilot|gemini|cursor-agent> \
  --scenario <lightweight|bugfix|feature|resume-repair> \
  --source-sha <source-commit> \
  --bundle-version <bundle-version> \
  --specify-version <specify-version>
```

The generated record is `not-executed` until an operator completes the actual
native host run and fills its environment, approvals, commands, observations,
evidence, and final outcome. Validate the record with:

```text
python scripts/validate_smoke_record.py validate \
  --file evals/smoke-records/<host>-<scenario>.json
```

Use `--require-executed` only for a release or support claim that requires a
real host result. A `not-executed` record is valid planning evidence and is
reported as missing live execution.

Each executed command must use a result such as `passed`, `failed`, `blocked`, or
`skipped`. A record with outcome `passed` must have zero exit codes for every
command, a passing result for every command, and at least one command or record
Verification entry. A failed record must include a failing result or nonzero exit
code. The validator rejects combinations that could turn a failed command into a
passing Smoke claim.

The native Spec Kit comparison flow uses the same input manifest for baseline and
updated runs:

```text
python scripts/native_spec_kit_compare.py init \
  --file evals/smoke-records/<host>-comparison.json \
  --comparison-id <comparison-id> \
  --source-sha <source-commit> \
  --specify-version <specify-version> \
  --host <host> \
  --scenario <scenario> \
  --input-path <input-manifest> \
  --input-sha256 <input-sha256>

python scripts/native_spec_kit_compare.py validate \
  --file evals/smoke-records/<host>-comparison.json
```

Run baseline and updated native `specify workflow run` sessions in fresh
projects with the same source fixture, host, Spec Kit version, input manifest,
provider, model, and gate choices. Record their actual Smoke files in the
comparison manifest, then run `native_spec_kit_compare.py compare`. The command
refuses to call a comparison executed until both records are real executed
runs. It does not infer semantic quality from installation or model output
length.
