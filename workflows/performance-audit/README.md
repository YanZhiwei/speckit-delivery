# Performance Audit Workflow

The optional Performance Audit workflow measures latency in CI, GitHub Actions,
Spec Kit, and Delivery sessions. It reads available records and reports
bottlenecks. Invoke it explicitly with a performance question.

```text
specify workflow run performance-audit \
  --input scope="分析 CI 和 SD 为什么耗时" \
  --input observation_window="当前仓库与指定运行记录"
```

The audit reports measured facts, hypotheses, limitations, and a recommended
next action in `SD_AUDIT_NEXT`. The
[audit command](../../extensions/delivery/commands/speckit.delivery.audit.md)
defines the possible recommendations. The workflow ends after reporting them.
