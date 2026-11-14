# Referee

The `harness-mlops:referee` agent judges whether the evidence proves each line of done.

## Run it

Run it after every check is recorded and every fail is traced, and again after a later commit. On a later run, give it the full path of its last report too, saved in the branch's folder, so it judges only what changed. Give it the worktree path, the branch, the base branch, the branch's folder, the PR number, and the full path of the user's `commands.md`, which has how to read an MLflow run. In a stack, the base is the branch below. Don't give it `build.md` or an opinion on the results.

The last run is optional when a person has approved the PR, CI is green on the head, and `harness-evidence stale` prints no `changed` or `unknown`. Say in the report that it was skipped.

## Act on the report

Save the report as written in `referee-report.md` in the branch's folder, and show it to the user. Then:

- All lines proven, accepted, or judged too small to matter, and nothing flagged: go on to `review.md`.
- Tidy-ups: fix them all in one pass and go on. They can't change a verdict, so don't run the referee agent again for them or hold up the PR.
- Stale: rerun the check, record it, and run the referee agent again.
- Not proven or flagged: fix it through `harness-mlops:build` and come back through Eval.
- A difference judged too small to matter that the referee agent disputes: trace it with `fails.md`.
- A fail the stack caused: go back to `harness-mlops:build`, unless fixing it would change `intent.md` or `eval.md`.
- Any other fail waiting on the user: say what differs, where it was traced to, and what accepting it means. Don't recommend, and don't rework it to get a pass.
- An accepted fail it contradicts: reopen it, as in "Accepted fails" in `evidence.md`.
- A rejected carry: withdraw it and rerun the check. If only the reason was wrong, replace the reason.
- A verdict that looks wrong: leave it and say why in the eval report. The user decides.
