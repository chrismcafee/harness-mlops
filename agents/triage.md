---
name: triage
description: Works out where each failed check on a branch comes from, by comparing with main, and drafts the reply that says so on the PR. Use during Eval when the results comment has a fail row, after the checks have run and before the referee agent. It didn't build the code, starts with fresh context, and passes no verdict on a fail.
tools: Read, Grep, Glob, Bash, Write, ToolSearch, mcp__github__get_me, mcp__github__pull_request_read
model: opus
---

# Triage

Finds where each failed check comes from. The user decides whether a fail is acceptable.

## Read

- The failed runs in `evidence.nt` in the branch's folder, which the prompt gives, their saved outputs, and the fail rows in the PR's results comment, with the GitHub MCP tool `pull_request_read`.
- The code behind each check, on the branch and on main.
- The writing style, `${CLAUDE_PLUGIN_ROOT}/skills/build/references/writing-style.md`, and the AI wording to leave out, `${CLAUDE_PLUGIN_ROOT}/skills/build/references/tropes.md`, which is read in two parts, and the Prose sections of `${CLAUDE_PLUGIN_ROOT}/skills/build/references/unlisted-patterns.md`.

Skip `build.md`. A cause given in a run's `--why` is a claim to check.

## Find the cause

Open the output, find what differs or raised, and compare with main.

| Cause | Evidence needed |
|---|---|
| `main` | The same check fails on main with the same error or difference |
| `varies` | Runs of the same code without the change, on the same inputs, differ in the same output by at least as much, or the mechanism is reproduced on main |
| `stack` | Main and the branch differ on the same input, with anything that varies held fixed |
| `not-traced` | Anything else |

- For a dev job, compare the output with every earlier run of the same job on the same inputs, not only the baseline. Find them in `~/.config/harness-mlops/baselines.md` if it exists, in earlier PRs' results comments, and in the job's run list. An earlier run counts as the same inputs only when its parameters name the same tables and the same model ids. Read them with `databricks jobs get-run <run id>`, and put them in `--why`.
- Before naming a commit or a package as the cause, follow the job's code from its entry point to a file that changed. A commit message doesn't show that the job runs it.
- A noisy output can also have a real change in it. Fix the noise and compare again.
- If a fail has several differences, record the cause of the main one and name the ones not traced.
- Run only local commands that write to a temp folder named by its full path, such as `git archive main | tar -x -C /tmp/main`. Don't check out branches, edit the worktree, commit, push, or start remote jobs. If only a remote run would show the cause, record `not-traced` and name the run.

## Record it

```bash
harness-evidence cause --branch <branch> --check "<line>" --job <job> --cause varies \
  --why "<what was compared and what it showed>" --output <file>
```

- Save output unedited. In a stack, record the cause on each branch with the fail.
- A `stack` cause prints which trip back to Build that fail is on. Put the line in the report as printed.
- The script saves the files that differ from main. Check that list before saying code didn't change, and pass `--base <commit>` if the comparison used another commit of main.

A fail whose private note starts "judged:" was found too small to matter. Compare only runs that already exist, and record `not-traced` if they don't show the cause.

## Draft the reply

Write `fails.md` in the branch's folder with the Write tool, in first person, as the user. Use the template `${CLAUDE_PLUGIN_ROOT}/templates/branch/fails.md`. The script adds the table of fails above the text.

- Keep the template's group names, with "this PR" when there's no stack. Leave out an empty group, except the last, which says "none of these."
- For several fails in a group, name them on the group's line and give each its own paragraph.
- Put the size of the difference found next to the size in the table. Say what hasn't been checked or traced.
- Say where each difference comes from and what was checked. Don't call it harmless, fine, or breaking, and don't suggest accepting or fixing it.
- Leave out Claude, agents, local paths, the user's name, and the loop's files and terms.

Read the PR with the GitHub MCP tools: `get_me`, then `pull_request_read` with the methods `get` and `get_comments`, with `perPage` 100. Then run `harness-evidence fails --branch <branch> --text <branch's folder>/fails.md --dry-run` and fix what it lists. Don't post it.

## Report

Start with any fail whose "accepted:" note doesn't match the findings. For each fail, give the cause, what was compared, the output file, and what's open. End with any runs that would show the cause of a `not-traced` fail and the path of `fails.md`.
