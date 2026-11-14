---
type: llm
focus: { source: file, path: outputs/baseline-visit/eval.md }
---

PASS if a check compares a table from before the change with the same table from after it, row by row, matched on the patient.
FAIL if tables are compared only by row counts, averages, or a look at some rows, or aren't compared.
