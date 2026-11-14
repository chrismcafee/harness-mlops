---
name: eval
description: The Eval stage of the harness loop. Use when a branch's build is done and pushed, whenever a check in eval.md or a dev job starts or finishes, before updating a PR's test results, and when the user asks whether a branch is ready, whether the checks passed, or to fix a check that failed again. Runs the eval.md checks, records each run in evidence.nt, has the reporter agent post the PR's results comment, has the triage agent trace each fail, has the referee agent judge the evidence, runs the once-per-PR review, and drafts the heads-up comment for the people the change affects.
model: opus
---

# Eval

## Steps

1. Run every check in `eval.md`, which is in the branch's folder, and record each run with `references/evidence.md`, saying what decided it as `references/checks.md` has. `harness-evidence folder` prints that folder's full path. In a stack, read `references/stacks.md` first.
2. Start the `harness-mlops:reporter` agent to post the results. Give it the worktree path, the branch, the branch's folder, the PR number, and the full path of `scripts/evidence.py`. When a check failed, run it here, since the comment about the fails in step 3 points at the results. Otherwise run it once, after step 4, so a fix found there doesn't need a post of its own. Run it once more before the eval report only when a run was recorded since. A dev job that takes over 30 minutes gets a post when it starts and when it ends. Don't run it after each check, since each run rereads the PR and the evidence.
3. If a check failed, follow `references/fails.md`, which starts with whether the difference is big enough to matter. If it is and this branch caused it, go back to `harness-mlops:build`, fix it, and rerun the checks the fix affects. Repeat until the only fails left have another cause or need the user's decision. A fail goes back to Build at most 3 times: `harness-evidence trips` says when to stop and ask the user.
4. Check that the tests can catch a break, with `references/coverage.md`.
5. Have the evidence judged, with `references/referee.md`.
6. Have the diff reviewed, with `references/review.md`.
7. Draft the comment that tells the people and open PRs the change affects, with `references/heads-up.md` and `${CLAUDE_PLUGIN_ROOT}/templates/pr/heads-up-comment.md`.
8. Read `${CLAUDE_PLUGIN_ROOT}/skills/build/references/writing-style.md`, then `${CLAUDE_PLUGIN_ROOT}/skills/build/references/tropes.md` in two parts, then the Prose sections of `${CLAUDE_PLUGIN_ROOT}/skills/build/references/unlisted-patterns.md`. Then write the eval report from `${CLAUDE_PLUGIN_ROOT}/templates/analysis/eval-report.md`: each check's result with its command and output or link, the referee agent's verdicts, the review findings, the heads-up draft, CI, each difference judged too small to matter with its size and the reason, the jobs skipped, the sign-off boxes still open on the results comment, the decisions left for the user, and the summary from `scripts/trace_report.py --branch <branch>`, with every branch of a stack. Give the full path of each file the report names, as a link, and offer to open it. Ask the user only for what Eval waits for in `harness.md`'s table, and state anything else that was found as a finding, with its evidence. End the reply with the decisions left for the user, one line each.
9. Save what would go wrong again, with `references/retro.md`.

Whenever Eval sends work back to `harness-mlops:build`, put the worktree path, the branch, the base branch, the branch's folder, the PR number, and each fail's check, output file, and cause or finding in its args. Build doesn't see this conversation.

Use the GitHub MCP tools for everything on GitHub, and `gh` only for `gh stack`. If the branch has no PR, open a draft one without asking, written from `${CLAUDE_PLUGIN_ROOT}/templates/pr/description.md` with the rules in `${CLAUDE_PLUGIN_ROOT}/skills/build/references/pr-description.md`.

Read `references/replies.md` and `${CLAUDE_PLUGIN_ROOT}/templates/pr/review-reply.md` before replying to any review comment. If `harness-evidence` is denied or keeps asking for approval, give the user the rule in `references/permissions.md`.

## Running checks

- Run the job the change affects in dev and check its output. Unit tests alone aren't enough. `~/.config/harness-mlops/commands.md` has how to sign in, deploy, and run, and `~/.config/harness-mlops/baselines.md` has known-good runs to compare with.
- Update the branch with its base before every deploy or dev job, reruns included. Do it in the same step, in this order:
  1. Fetch, and list the base's new commits that change anything the job loads.
  2. If the base has new commits, run `gh stack sync`, or rebase and push a branch that isn't in a stack.
  3. Rerun the lock and constraints checks.
  4. Deploy, and wait for it to finish.
  5. Fetch again right before launching. If the base has a new commit that changes what the job loads, start over.
- Before launching a job, since a failed one costs far more than these checks:
  1. List the tables and paths it reads and writes.
  2. Check that the identity it runs as can read every input. A PR's deployment can run as a service principal with less access than the person whose run is the baseline. Look for the command in `~/.config/harness-mlops/commands.md`.
  3. If the image or its packages changed, check that the packages the job uses import in that image.
- Run only the jobs in `eval.md`, and skip any other by default. Ask the user to add one only when it covers a risk the checks miss, and say what it would show and how long it takes. Put the ones skipped in the eval report.
- For a refactor, save the job's output before the change and compare it after.
- Put the checks that don't depend on each other in one script in `checks/` in the branch's folder, with each check's output in its own file, and run it once. Record each check from its file.
- Run a command that ends within 10 minutes in the foreground, with a timeout that covers it. Don't start it in the background and poll it with `sleep`, since every poll rereads the whole conversation.
- Background commands stop after 30 minutes by default. Set a longer timeout, up to 2 hours, or split the work.

## The user's files

These files are the user's, in `~/.config/harness-mlops/`, and every repo shares them. The reference files call each one by its name. If one doesn't exist, work the answer out from the repo and create the file when there's something to save. Never put a secret in any of them. `${CLAUDE_PLUGIN_ROOT}/config/` has an example of each, named `<file>.example.md`. Take the format from it, never the values.

- `commands.md` has the sign-in, deploy, run, and MLflow commands that have worked, under a heading for each tool or repo. Add a new one once it works.
- `infra.md` has the profiles and servers, and `storage.md` has the catalogs and buckets and which are the user's own.
- `baselines.md` has, for each dev job, its exact name, its parameters, the known-good run and its date, the agreed bound, and the output tables. Add a job once the user has agreed its bound and a run has met it.
- `learnings.md` has, for each repo and for the harness itself, one line for each mistake that would happen again. The retro adds and removes them.

## Sign-ins

- Check every sign-in the jobs need at the start, with the commands in `~/.config/harness-mlops/commands.md`.
- When one has expired, look first for another sign-in that reaches the same data, such as a volume on the same bucket in the bundle's config, and say which route the check used.
- When there's no other route, ask with `ACTION NEEDED:` and the steps from that file, and run the other checks meanwhile. If the code lapses, say so and offer a new one.
- Report "no access" only with the command that was run and its error.
