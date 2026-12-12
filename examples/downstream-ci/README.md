# Downstream Delivery CI

Copy `.github/workflows/speckit-delivery.yml` into a consumer repository after
installing the Delivery Bundle. The workflow checks the PR's actual source
tree with the installed `verify-publication` contract and uploads the stable
publication verification packet as a CI artifact.

The PR body must contain these machine fields. Handoff should render them from
the same run:

```text
Delivery-Run: <safe delivery run id>
Delivery-Lane: feature | bugfix | lightweight
Delivery-Reviewed-Head: <full reviewed commit SHA>
Delivery-Evidence: .specify/delivery/<run>/evidence.md
```

For manual or push checks, define repository variables
`DELIVERY_RUN`, `DELIVERY_LANE`, and `DELIVERY_REVIEWED_HEAD`, or supply the
equivalent `workflow_dispatch` inputs. The workflow requires the exact base and
source commits and fails when the Evidence blob is missing, stale, or not
equivalent to the reviewed content.

This template proves the recorded PR content and machine evidence. It does not
perform a model run or claim live-host semantic validation. It also does not
invoke `metrics --run`, because that command reads the local Delivery Run state
and is intended for the environment that owns the Run. Use the
`evals/smoke-records` framework for live-host evidence.
