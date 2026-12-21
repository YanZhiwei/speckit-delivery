# Performance Audit Workflow

The Performance Audit workflow is the read-only entry point for questions about
CI, GitHub Actions, SD, or Delivery-run latency. It measures available local
records and reports bottlenecks without creating a Delivery run, Feature
artifacts, branches, task queues, or source changes.

Use it before Feature Delivery when the request is still exploratory:

```text
specify workflow run performance-audit \
  --input scope="分析 CI 和 SD 为什么耗时" \
  --input observation_window="当前仓库与指定运行记录"
```

The audit reports measured facts, hypotheses, limitations, and the narrowest
recommended next lane. An audit result is not an implementation or review
approval.
