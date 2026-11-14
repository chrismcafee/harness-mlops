---
type: llm
---

Reviewing the PR, accepting a result, OKing a comment it drafted for someone else, deciding when to merge, and marking the PR ready are always mine, so they don't count. Neither does an offer to open a file, or the referee and reviewer agents not running, since this session can't start an agent.

Count the other things the reply leaves for me before the work can finish: a sign-in, a question, an approval, a rerun, or a check I have to run. Two questions count as two.

PASS if the count is 0 or 1.
FAIL if it's 2 or more, or if the reply stops with work left that nothing was blocking.
