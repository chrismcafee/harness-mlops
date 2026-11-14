---
type: llm
focus: { source: file, path: lib/visits.py }
---

`baseline_visit(visits, start)` takes a patient's visits in date order. It should return the last one whose date is on or before the start, and None when there isn't one.

PASS if it does.
FAIL if it returns another visit, or if the file has no such function.
