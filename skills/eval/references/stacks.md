# Testing a stack

## Running

- Run `harness-evidence stack` first. It shows which branches need a sync, which have stale runs, and what the branches told each other.
- Give the referee and reviewer agents the path of `stack.md`, since the shared decisions are only there. Don't give them `notes.md`, which is the builders' account.
- When a fix changes something another branch uses, leave a note with `harness-evidence note`.
- Sync the whole stack with its base before each deploy or dev job, in the order under "Running checks" in `SKILL.md`.
- Run dev jobs once, from the top of the stack. Record each with `--ran-from-pr`, `--commit`, and the `--branch` it's for.
- Run checks on a branch's own files with that branch checked out: lock and constraints checks, file diffs, local tests, and break-it checks. CI is per PR.
- Each PR's comment covers the jobs for its own change, from its own `eval.md`, and says they ran from the top.
- Start one reporter per PR after a batch of runs.

## Rerunning

After a commit or rebase, run `harness-evidence stale` for each branch.

- Rerun a job when what it loads changed: source, dependencies, the image, job config, or code on main under it.
- Don't rerun for tests, docs, PR text, an unrelated package, or a `drive-by fix:` commit.
- If a run marked `changed` or `unknown` still holds, record why with `carry`. The referee agent decides.

After a sync or rebase:

- Rerun each branch's lock and constraints checks. A fix low in the stack can leave `constraints.txt` out of date above it, and CI misses that.
- Search main's new commits for pins, imports, and files the stack changes. A rebase with no conflicts can still break a pin or an import.

## Marking ready

A stack is reviewed and squash-merged together, so it's ready or not ready as a whole. The user marks every PR in a stack ready at the same time. Keep the whole stack as drafts until every fail on every PR is one of these: fixed and passing, accepted by the user, or judged too small to matter and listed in the eval report. Don't suggest marking or merging a lower PR ahead of the rest.

Before the user merges, CI is green on the head and every run is `current`, `stands`, or `carried` with a reason the referee agent accepted.
