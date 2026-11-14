# Coverage

Do this once no check fails because of the build, and before the referee agent runs.

1. Have the `harness-mlops:scout` agent trace each changed function, table, schema, and job to its callers, downstream jobs, and readers, including other repos. Match each path to a check in `eval.md`. List any path with no check in the eval report, with the test or job to add.
2. For each line of done, break the code in a scratch copy and run its check, which should fail. In a stack, make the copy from the branch being recorded, whichever one is checked out. Record it with `--why "break-it: <what was broken>"`: `pass` if the check failed, `fail` if it still passed. A run recorded that way stays out of the PR comment and doesn't replace the check's own run. A `fail` here goes back to `harness-mlops:build` to add a test that catches it. If a dev job is too slow to repeat, use the test under it and say so. Do every break in one script, so the copy is made once. Delete the copy.
