# Evidence

`harness-evidence` records each run in `evidence.nt` in the branch's folder and writes the PR comments from it. `harness-evidence folder` prints that folder. The file is append-only. If the command isn't on the path, use `scripts/evidence.py` in the eval skill's folder. Every subcommand has `--help`.

## Record a run

```bash
harness-evidence record \
  --check "<line of done, word for word>" \
  --why "<what the run showed, such as 0 of 37 feeds differ>" \
  --result pass \
  --how <test, ci, script, search, job, or judge> \
  --test <the test's name> --exercises "<what it runs and compares>" \
  --job <job name> \
  --command "<command>" \
  --url <run link> \
  --covers <paths the job loads> \
  --reads <tables> --writes <tables> \
  --output <file> \
  --script <file>
```

- Record a long job as `running` when it starts, and again when it ends.
- Record a fail as `fail` and say what differs. Only the user accepts a fail. Claude can judge a difference too small to matter, as in `fails.md`, with a private note starting "judged:".
- `--job` is needed when several jobs prove one line. Keep the job name out of `--check`.
- `--covers` goes on every dev job: every package of the repo it installs, the lock file, the image inputs, and its config. A later commit outside those paths leaves the run valid.
- `--output` goes on every comparison. Save what the tool printed, unedited.
- `--how` goes on every run, and says what decided the result. `checks.md` has each kind, what to record with it, and where a test or script written for a check is kept.
- `--script` goes on every check that runs a script or query written for it, such as one that compares a job's tables with the baseline's. Write it to a file, run that file, and record the same file, so the referee agent and the PR's reviewer read the code behind the output.
- `--metric` records a number, such as `--metric eval_loss=0.24,baseline=0.25,lower,within=0.02`. Use one per metric and take the bound from `intent.md`. Use `decide` when there is no bound. A `pass` outside a bound is refused.
- `--ref mlflow=<url>` goes on every Databricks or Dagster job that logs to MLflow, once it ends. The user's `commands.md` has how to find the run. Link each fold or child run the check relies on, with labels such as `mlflow-fold0`. If the job logs nothing there, or the run can't be opened, say so in `--private-note`.
- Take metrics from the MLflow run, and compare its params and installed packages with the baseline's. Save what was read with `--output`.
- `--ref label=url` also links a record in any other system, such as a lineage page.
- `--ci-pr <PR>` records CI from the PR's own checks. Use it for every CI result. Read the PR first with the GitHub MCP tool `pull_request_read` and the methods `get`, `get_check_runs`, and `get_status`, with `perPage` 100.
- `--started-at` is the start time from the run's page, for a run recorded later.
- The run recorded last is the one that counts, whatever its start time. To correct a record, record the run again.
- When the baseline run also had other package versions, say which in `--private-note`.
- `--branch`, `--commit`, and `--ran-from-pr` are for runs made from the top of a stack.

## Published runs

Only runs for a line under `## Done` are published. Their `--check`, `--why`, `--job`, and `--command` appear word for word, so write them for a reviewer and leave out Claude, agents, local paths, and the loop's files and terms. The script refuses to post text that has them, or anything that looks like a credential. Fix the wording. Never post it another way to get around that.

- `--private-note` is for the user and the referee agent, and is never published.
- `--kind process` keeps a run out of the comment. Use it for a line about the PR itself, such as "The PR is a draft".
- `reword` gives a line of done public wording when its text can't be posted. It has to make the same claim.

## Post the results

The reporter agent does this:

```bash
harness-evidence comment --note "<sentence>"               # the results comment
harness-evidence testing --summary "<a few sentences>"     # the description, with its Testing section
```

- The script can't call the GitHub MCP. `hooks/github.py` saves what `get_me` and `pull_request_read` return, and the script reads the PR from there. It says what to read when something is missing or more than 10 minutes old.
- Each command writes a file in the branch's folder and prints the call that posts it. The body in that call is `@` and the file's path, and the hook swaps in the file's text, so make the call word for word.
- Add `--dry-run` to preview without writing the file.
- `comment` keeps the sign-off boxes the user ticked on the PR, as `checks.md` says, so read the PR's comments right before running it.
- `comment` and `fails` both edit their comment in place, and its edit history is the only record on the PR of earlier results. Tell the user a comment was updated.
- When something was published that shouldn't have been, an edit leaves it in the comment's history. Give the user the comment's link and ask them to delete it on GitHub. Then read the comments again and run `comment` and `testing`.

## After a new commit

`harness-evidence stale` prints whether each run still holds at the head. A run from the top of a stack is compared with that PR's head.

- `carry` records why a run still holds after a file it covers changed. `--all-changed` gives every changed run the same reason.
- `carry --replace` fixes a wrong reason, and `carry --withdraw` takes one back. Both drop every earlier carry on that run, so a new reason has to cover all the changes since the run.
- `retire` drops runs that no longer count, such as a renamed job's. They stay in the file.

## Accepted fails

When the user accepts a fail, record the run again as `fail` with a private note starting "accepted:", with their reason and the facts they were given. Never mention it on the PR. If the referee or triage agent is still running, check its report against those facts first.

The fail goes back to the user when:

- a reviewer, the referee agent, or the triage agent contradicts its cause or a fact it was accepted on
- a rerun gives a different result

Record it again as `fail` with a private note starting "reopened:", saying what changed and who raised it. Fix `--why` and record the cause again if they were wrong. Give the user the old facts, the new ones, and what's open, without a recommendation.

If a rerun fails with exactly the same differences and numbers, the acceptance holds. Record it with an "accepted:" note that names the earlier run. Never retire an acceptance.
