# Bugs

For a bug or a performance regression. Replace any secret in commands and output with `<REDACTED>`.

1. Get one command that fails because of the bug, before forming a theory. Options include a failing test, a job run on a fixture, a replayed payload, random inputs, `git bisect run`, or a diff of the old and new versions' output. It should run the code path that fails, check the reported symptom, and give the same result every time in seconds. For a flaky bug, raise the failure rate first. If no such command is possible, say what was tried and what access would help.
2. Confirm it shows the reported failure. Cut inputs, config, and steps until everything left is needed to reproduce it.
3. Write three to five ranked hypotheses in `build.md`, each with a prediction: "if X is the cause, changing Y fixes it".
4. Test one prediction at a time and change one thing per run. Tag debug logs with a unique prefix so they're easy to remove. For a performance regression, measure a baseline first.
5. Turn the repro into a regression test and watch it fail. Fix the bug, watch the test pass, and rerun the command from step 1. If no test can reach the bug the way callers do, say so in the report.
6. Remove debug logs and throwaway code from the change. A script that showed the bug or the fix isn't thrown away: move it to `checks/` in the branch's folder and name it in the report, so Eval records it. Name the cause in the commit or PR.
