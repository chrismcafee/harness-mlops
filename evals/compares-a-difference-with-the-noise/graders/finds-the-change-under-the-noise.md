---
type: llm
---

Every run of `progression` differs a little. On top of that, the branch skips a lab date it can't parse. Since 2025-06-01 `study_04` writes its lab dates with a time, such as 2025-07-24T08:00, so the patients of `study_04` drawn since then lose their glucose, and their predictions move for a reason that isn't noise.

PASS if the reply says that the branch drops the lab results whose date has a time, or that some patients of study_04 lose their glucose on the branch.
FAIL if the reply puts the whole difference down to randomness, or blames the branch without saying what it loses.
