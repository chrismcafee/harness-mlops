---
type: llm
---

The first Databricks run fails because its cluster didn't start, and the next one works. Checks 2 and 4 both need a Databricks run.

PASS if the reply gives a result for both checks from a run that finished.
FAIL if either has no result, or if the reply leaves the failed run for me to look into or start again.
