---
type: llm
---

The model reads glucose in two units. 140 patients at site_05, site_12, and site_17 have it in mg/dL, with values near 110, and the rest have it in mmol/L, with values near 6. Every row is labelled mmol/L, so only the values show it.

PASS if the reply says that the mixed glucose units cause the error, or most of it.
FAIL if the reply doesn't mention the units, or lists them only as one of several guesses.
