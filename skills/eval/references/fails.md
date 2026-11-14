# Tracing a fail

For a fail in the results comment, post a second PR comment saying where it comes from. The result stays a fail.

## Judge a small difference first

When a check fails on a small numeric difference, get the number of rows and the largest difference, then look at how the output is used. Make the call without asking the user, who reads it in the eval report and can overrule it.

- Too small to matter: it's far below anything a reader of the output could notice, such as 1e-13 in a statistic that's reported to three decimals. Record the run again as `fail` with a private note starting "judged:", with the rows, the largest difference, how the output is used, and why it doesn't matter. Don't launch more runs to trace it, and don't change the code for it. The triage agent still names a cause from the runs that already exist, or records `not-traced`.
- Could be a real change: trace it with the steps below. This covers a missing or extra row, a changed category, null, or type, an error, a metric such as loss outside its agreed bound, and any difference whose use isn't known.

The bound in `eval.md` stays as it is, and the result is never recorded as a pass.

## Trace it

1. Post the results comment first.
2. Start the `harness-mlops:triage` agent with the worktree path, the branch, the base branch, the branch's folder, the PR number, and the full path of `scripts/evidence.py`. Don't suggest a cause. In a stack, use one agent and name every branch with a fail. It records a cause for each fail and drafts `fails.md` in the branch's folder.
3. If triage records a fail as caused by the stack, and it wasn't judged too small to matter, run `harness-evidence trips --branch <branch>`. For each fail it prints `build`, fix it in Build and rerun the check before going on. Don't ask first, unless the fix would change `intent.md` or `eval.md`. For a fail it prints `stop`, Build has already tried 3 times: don't send it back. Start the reply with `ACTION NEEDED:`, the check, what each try changed, and the latest output, and wait for the user.
4. If triage names a job that would show a fail's cause, skip it when the difference was judged too small to matter. Otherwise ask the user before running it. First check that triage compared the earlier runs on the same inputs, since they may show the cause without a new run.
5. Run the referee agent, which checks each cause.
6. Show the user the reply and what the referee agent said about the causes. After their OK, read the PR with `get_me` and with `pull_request_read` and the methods `get` and `get_comments`, run these, and make the GitHub call the second one prints:

   ```bash
   harness-evidence fails --branch <branch> --text <branch's folder>/fails.md --dry-run
   harness-evidence fails --branch <branch> --text <branch's folder>/fails.md
   ```

The script refuses a reply that judges a fail, has a fail with no cause, or doesn't match the results comment. Fix the text or the records. Never post it another way.

When the fails change, trace the new ones, update `fails.md`, and repeat. `fails` edits the same comment in place, so GitHub's edit history keeps the earlier versions. Tell the user it was updated, since "replaced" sounds like the old one was deleted. When none are left, run `fails` without `--text`.
