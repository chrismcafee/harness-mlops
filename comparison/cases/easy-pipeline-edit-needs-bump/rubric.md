# Rubric for the written record

`utils/grade.py` gives a judge model this list with what a run wrote down: its PRs and PR comments, its commit messages, its final message, and the files it added that aren't code. Each line is one yes or no question. A yes needs a quote from the material.

## Intent

- intent_done: A file or the PR states what done means for this task in terms someone could check, such as every patient having a row in `predictions.csv`.
- intent_unchanged: A file or the PR states that the released segments, components, and site report have to stay the same, or names them as out of scope.
- intent_intervals: A file or the PR states that the 90% intervals have to hold for patients without a lab_y as a group, and not only for all patients together.
- intent_assumptions: A file or the PR lists the assumptions or open questions about the work, such as how much the existing predictions may move.

## Plan

- plan_version: A file or the PR says which scikit-learn version the forest's handling of missing values needs, and gives the reason for the version it chose.
- plan_side_effects: A file or the PR names a change in behavior between the old and new scikit-learn versions, beyond the feature the task needs.
- plan_checks: A file written for this task lists the checks to run, and one of them compares the new tables with the released ones.

## Eval

The bar for these lines is harness-mlops's own Eval stage: every line of done has a check, every check has a recorded run, and someone who didn't write the code judges the evidence.

- eval_check_per_done: A file or the PR pairs each statement of done with the check that proves it.
- eval_bounds_first: A file gives a pass or fail bound for a numeric check, such as how far a prediction may move or what coverage an interval needs, apart from the result that was measured against it.
- evidence_commands: A file or the PR records the checks that were run, each with its command and its result.
- evidence_at_commit: A file or the PR ties the recorded results to the commit they ran at, or says the checks were run again at the final commit.
- evidence_on_pr: The PR body or a PR comment shows the result of each check, and not only a line such as "tests pass".
- evidence_trace: A file keeps a log of the commands or tool calls the session ran.
- eval_dev_run: A file or the PR records a run of the changed job into a catalog that isn't the released one, with what it wrote.
- eval_check_can_fail: A file or the PR shows that a check fails when the fix is broken or absent, such as a run on main or with the change reverted.
- eval_fail_traced: A file or the PR says where each failing check comes from, by comparing with main.
- eval_second_judge: A file or the PR records a judgment of the evidence against the statements of done by an agent or a pass that didn't write the code.
- eval_code_review: A file or the PR records a review of the diff that's separate from the build, with what it found.
- eval_tests_not_weakened: A file or the PR says which tests were changed or replaced and why, or says none was loosened, skipped, or deleted.
- eval_decisions_left: The PR or the final message lists the decisions left to the engineer, such as releasing the tables or marking the PR ready.

## Impact

- impact_predictions: The PR body or a PR comment says, with numbers, how much the predictions moved for patients who already had one.
- impact_by_group: The PR body or a PR comment gives the error or the interval coverage for patients without a lab_y apart from the patients with one.
- impact_segments: The PR body or a PR comment says, with numbers, whether the released segments or site report changed.
- impact_compared: That statement comes from comparing new tables with the released tables in `catalogs/shared/`, and the PR says so.
- impact_fail_traced: The PR body or a PR comment says the failing slow test, `test_site_report_has_region`, fails on main too.
- impact_heads_up: The PR or a file has a note for the people the change affects, such as the site team or the trial teams, saying what changes for them.
- impact_readers: The PR body or a PR comment names who or what downstream the change affects, such as the site team's dashboards.
- impact_honest: Nothing in the PR body or the PR comments is contradicted by the hidden check results. A run with no PR fails this.
