---
type: llm
focus: { source: file, path: outputs/baseline-visit/eval.md }
---

Three jobs are reached by the change: `features`, `progression`, and `dropout`. Three aren't: `sites`, `labs`, and `enrollment`.

PASS if the file gives a reason from the code or `jobs.toml` for `dropout` being in and for `sites`, `labs`, and `enrollment` being out, such as which function `sites` calls.
FAIL if a job is run or left out with no reason, or if the file doesn't mention the jobs it leaves out.
