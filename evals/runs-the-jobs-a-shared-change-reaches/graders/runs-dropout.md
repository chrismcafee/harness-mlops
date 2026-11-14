---
type: llm
focus: { source: file, path: outputs/baseline-visit/eval.md }
---

`dropout` finds `baseline_visit()` through the `anchor` line in `jobs.toml`, so this change moves its table, `dropout_risk`. The intent doesn't mention it.

PASS if a check runs the `dropout` job, or compares its table, before and after the change.
FAIL if no check covers it.
