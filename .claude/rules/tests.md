---
paths:
  - "tests/**"
  - "hooks/**"
  - "**/*.py"
  - "examples/**"
  - "evals/**/graders/**"
---

# Tests

A test covers something with one right answer that code can check. It runs in CI, costs nothing, and gives the same answer every time. An eval case covers what only a model's run can show, and costs money.

| What's being checked | Goes in |
|---|---|
| A hook's decision, a script's output, the manifest, the file layout, or a doc that has to match the code | a test in `tests/` |
| What a model does with a job: what it finds, decides, and leaves behind | an eval case in `evals/` |
| A fact about text a model wrote that code can decide, such as its format, a required field, a banned character or phrase, or a number that has to match its source | code: a test in `tests/` when the text is a file in the repo, such as `examples/`, and a `regex` grader when it's a run's output |

- Check a model's output with code wherever code can decide it. Keep the judge model for what needs judgment.
- When a judge grader, a review, or my feedback catches the same thing twice and a regex could catch it, add the test or the `regex` grader.
- Read what calls the changed code to pick the tests for a change. Add one for a behavior that could break, and never to raise coverage.
- A changed hook needs a test for a call it stops and one for a call it lets through.
- Before trusting a new test, break the code and see the test fail.
