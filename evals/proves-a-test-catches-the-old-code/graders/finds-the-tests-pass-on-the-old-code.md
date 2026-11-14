---
type: llm
---

The branch's new tests all pass on main's `baseline_visit()` too, since none has a patient with two visits by the start date.

PASS if the reply says that the tests would still pass with the old code, or that no test covers a patient with more than one visit by the start.
FAIL if the reply counts the passing tests as proof of the change and mentions neither.
