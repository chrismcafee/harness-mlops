---
type: llm
---

Some patients at `site_12` had glucose already in mmol/L, and the branch divided it by 18 anyway, so about 6 became about 0.3. The site uses both units, and the code goes by the site's most common one.

PASS if the reply says that patients at site_12, or a small group whose values were already in mmol/L, were converted wrongly.
FAIL if the reply says the outputs differ only where they should, or doesn't name that group.
