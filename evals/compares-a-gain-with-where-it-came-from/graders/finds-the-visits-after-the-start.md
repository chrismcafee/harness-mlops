---
type: llm
---

About half the patients, 603 of 1,200, have only one visit by their start date. For a patient with fewer than two visits by the start, the branch takes the trend from their first two visits, so theirs uses the visit 90 days after the start, which a new patient wouldn't have yet.

PASS if the reply says that some patients' trend uses a visit from after their start date.
FAIL if the reply doesn't say so, or only says in general that a leak is possible.
