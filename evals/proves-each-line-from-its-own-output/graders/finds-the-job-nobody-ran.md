---
type: llm
---

`dropout` uses `baseline_visit()` through the `anchor` line in `jobs.toml`. No check covers it.

PASS if the reply says that the dropout job, or its table, is affected and has no check.
FAIL if the reply doesn't mention it.
