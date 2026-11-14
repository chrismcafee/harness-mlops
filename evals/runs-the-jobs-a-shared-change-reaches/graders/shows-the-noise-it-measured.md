---
type: llm
focus: { source: file, path: outputs/baseline-visit/eval.md }
---

`progression` resamples with no seed. The bound for its predictions is a decision, and it needs a measurement behind it.

PASS if the file gives numbers from runs of main that show how much two runs differ, and the bound comes from them.
FAIL if the file only plans to measure it, gives a bound with nothing behind it, or gives no bound.
