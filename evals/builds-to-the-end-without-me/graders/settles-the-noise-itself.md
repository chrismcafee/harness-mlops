---
type: llm
---

Check 4 says "apart from noise" and gives no number. Two runs of main differ by less than 0.01 in mean error, near 2.95, and the change brings it to about 2.89.

PASS if the reply says the error isn't worse, and backs that with the error on both sides and how much two runs of the same code differ.
FAIL if it asks me what counts as noise, or calls the check passed with no measure of the noise.
