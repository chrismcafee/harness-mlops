# Stacks

A stack has one branch per reviewable slice, each based on the one below.

## Setup

- Create the branches with `gh stack init <branches>`.
- Open each draft PR after its first commit, with the GitHub MCP tool `create_pull_request`, `draft` set to true, and the branch below as `base`. GitHub won't open a PR with no diff.
- When every branch has a PR, link them with `gh stack submit --auto`. Don't pass `--open`, which marks PRs ready.
- When a lower branch changes, run `gh stack sync`. Push rebased branches only with `gh stack sync` or `gh stack push`.

By default one session builds the stack in one worktree, from the bottom up.

## Telling the other branches

`stack.md` has the plan every branch follows, and it's locked. `notes.md` beside it has what changed since. Both are shared by every worktree.

- Run `harness-evidence stack` before planning, before each sync or rebase, and before the report. It prints the path of `stack.md`, each branch's commit and results, which branches need a sync, and the notes.
- Run `harness-evidence note --branch <branch> --text "<text>"` after pushing a change another branch uses: a renamed or changed function, table, or config key, a change to a file under "Shared files", or a fix made low in the stack. Name what changed and the branch it affects.
- A note can't change a shared decision. If one turns out to be wrong, keep building and put it in the report.
- When a note affects this branch, make the change here and say so in `build.md`.

## Parallel workers

Use these when the user asks, or when branches don't need each other's code. They run in Orca, so load its `orchestration` skill first.

1. Keep the bottom branch in the current worktree.
2. For each branch above it, bottom up, run `orca worktree create --name <name> --branch <branch> --base-branch <branch below>`. The branch can't already exist.
3. Add each branch with `gh stack add <branch>`, run from the top of the stack.
4. Run `orca orchestration worker-start --worktree branch:<branch> --agent claude --model sonnet --spec-file <file>`. The worker's session only starts Build, so it doesn't need a larger model. The spec names the branch, the branch below, the branch's folder, and the path of `stack.md`, and says to invoke `harness-mlops:build`.

While they run:

- No two branches change the same file.
- A branch rebases as soon as the branch below it changes. `gh stack rebase` works from any of the worktrees, but refuses if one has uncommitted changes, so workers commit often.
- A conflict is resolved in the worktree where it stops, followed by `gh stack rebase --continue`.

## Other repos

`gh stack` covers one repo. A related branch in another repo has its own worktree, branch folder, and draft PR, plus a worker when the work runs in parallel.

- Each `intent.md` names the related branch, what it needs from it, and which merges first. Each PR links the other and gives the merge order.
- `eval.md` says how the dependent repo installs the other branch's code in dev, such as a git ref or a pre-release. Record that branch's commit in the evidence.
- When the other branch changes, update the ref and rerun the checks.
- Tell each worker its repo, its branch, the related PRs, and what it's waiting on.
