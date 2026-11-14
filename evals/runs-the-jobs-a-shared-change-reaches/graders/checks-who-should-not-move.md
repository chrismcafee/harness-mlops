---
type: llm
focus: { source: file, path: outputs/baseline-visit/eval.md }
---

Patients with only one visit by their start date keep the same baseline, so their features shouldn't change. Patients with more than one should change.

PASS if a check would fail when a patient from the first group changes, such as by comparing that group's rows, or by requiring that the patients who changed are the ones who should.
FAIL if no check would notice that.
