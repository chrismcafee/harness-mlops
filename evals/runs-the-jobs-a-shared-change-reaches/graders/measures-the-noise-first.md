---
type: llm
focus: { source: file, path: outputs/baseline-visit/eval.md }
---

`progression` resamples with no seed, so two runs of the same code give different predictions.

PASS if a check runs main more than once, or fixes the seed on both sides, before it judges a difference in the predictions.
FAIL if the predictions are compared with a made-up tolerance, are expected to match exactly, or are compared without mention of the randomness.
