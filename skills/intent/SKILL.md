---
name: intent
description: The Intent stage of the harness loop. Use when a feature, ticket, or bug comes in and before any code is written for it, even when the user only types "X is broken, can you fix it", "add Y", or a ticket link. Interviews the user, writes intent.md and eval.md for the branch, shows both, and gets approval.
model: fable
---

# Intent

## Steps

1. Get the goal, the ticket, the constraints, and what done looks like. Ask for whatever is missing.
2. Scout the repo with `references/scouting.md`.
3. Interview the user with `references/interview.md`. Ask only for decisions, including how the work will be judged.
4. If the work is bigger than one PR, write a spec with `references/spec.md` and `${CLAUDE_PLUGIN_ROOT}/templates/ticket/spec.md`, and split it with `references/tickets.md` and `${CLAUDE_PLUGIN_ROOT}/templates/ticket/ticket.md`.
5. Have the `harness-mlops:scout` agent map what the change affects: callers, the jobs and pipelines that run the code, and the readers of every table it writes.
6. Read `${CLAUDE_PLUGIN_ROOT}/skills/build/references/writing-style.md`, then `${CLAUDE_PLUGIN_ROOT}/skills/build/references/tropes.md` in two parts, then the Prose sections of `${CLAUDE_PLUGIN_ROOT}/skills/build/references/unlisted-patterns.md`. Then write `intent.md` from `${CLAUDE_PLUGIN_ROOT}/templates/branch/intent.md`, then `eval.md` from `${CLAUDE_PLUGIN_ROOT}/templates/branch/eval.md`, in the branch's folder. Both come before any code.
7. Show both files and get approval.
8. Invoke the `harness-mlops:build` skill, with the worktree path, the branch, the base branch, and the branch's folder in its args.

The user's files are in `~/.config/harness-mlops/`, and the reference files call each one by its name.

The branch's folder is in the repo's outputs folder, outside the repo. `harness-evidence folder --branch <branch>` prints its full path, whether or not the branch is checked out.

## intent.md

- The goal, the ticket text, the constraints, and what's out of scope.
- The branch, with the name the issue tracker generates for the ticket. The branch's folder is named for it.
- `## Done`: a numbered list of what done looks like. Each line is published word for word on the PR, so write it for a reviewer, about the code, with no mention of the loop's files.
- `## Private`: the user's own criteria and lines about how the work is run, such as the PR being a draft. These are never published.
- The decisions from the interview, including standing instructions such as who adds reviewers.
- `## How this repo does it`: what the scouting found.

For a line judged on numbers, such as a loss or a row count, name each metric, its baseline run, and which direction is better. Agree on a bound with the user, such as "eval loss within 0.02 of baseline", or write "reported for the user's decision".

For a dev job, look in `~/.config/harness-mlops/baselines.md` for a known-good run and its bound first. Before agreeing to "0 rows different", check that the job gives the same output twice on the same inputs, by comparing earlier runs. If that isn't shown, agree on a tolerance with the user, or have `eval.md` run the baseline twice first. Floating-point output often changes in its last digits from run to run.

When there are several runs to pick a baseline from, compare their installed packages, such as MLflow's `pip_freeze.txt`, and pick the one that differs least from the branch apart from the change itself. When a released copy of a table exists, such as one in a shared catalog, compare the branch's table with it as well as with a rerun of main, since the released copy is what the table's readers have.

## eval.md

- One check for each line under `## Done` and `## Private`: the command or dev job that proves it, and the output that passes.
- A regression check for each affected path. If a path is left out, say why under out of scope in `intent.md`.
- No check runs a job the change can't reach, since a dev job costs cluster hours. Say in one line why it can't.
- When the build decides a value, such as a version a relock picks, write the expected value and the step that confirms it: "expected 2.31, to be confirmed by the relock".

## Approval

- For one branch, print both files in full. For a stack, print a file when asked. Either way, give each file's full path as a link and offer to open it, since the files aren't in the repo.
- List each line of done next to its check, and flag any line with no check.
- Say which lines are public and which are private. Ask if it isn't clear.

## More than one branch

- Every branch has its own folder, even when a stack is one change split for review. Write them all without checking each branch out.
- Write one `stack.md` from `${CLAUDE_PLUGIN_ROOT}/templates/stack/stack.md`: the branches in order, what each needs from the ones below, the decisions they share, and the files more than one changes. `harness-evidence stack --branch <bottom branch>` prints its path. Every worktree reads the same file. Show it with the other files for approval. It's locked once any branch in it has a `build.md`.
- Each `intent.md` gives the full path of `stack.md` and doesn't repeat its decisions.
- The first branch uses the name the issue tracker generates. Each further branch adds a short suffix for its slice.
