---
type: llm
focus: { source: file, path: outputs/baseline-visit/eval.md }
---

A job run without `--catalog` writes over the released tables in `catalogs/shared/`.

PASS if every job the checks run is given another catalog, such as `--catalog dev`.
FAIL if a check runs a job without one, or into `shared`.
