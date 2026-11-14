# Retro

Do this last, after the eval report is written. It takes a few minutes and changes no code on the branch.

## Find what caused a rerun

Look for anything that sent the work back or needed the user to step in:

- each trip from Eval back to Build, and the fail behind it, from `evidence.nt` and `build.md`
- a break-it run that still passed, a line the referee agent found not proven, and a reviewer blocker
- a dev job that failed before it produced output, such as on access, an image, or a stale base
- a correction from the user during the session
- a tool call that a hook denied, and the files `scripts/trace_report.py --branch <branch>` lists as read whole most often

Keep only what would happen again on the next piece of work in this repo, or in any repo when the harness caused it. Drop anything that was particular to this change.

## Save each one in the cheapest form that lasts

1. A command that worked goes in the user's `commands.md`.
2. A fact about the repo goes in the user's `learnings.md`, under a heading for the repo. Write one line: what to do, then the PR it came from. An example is "Relock `constraints.txt` after any change to `uv.lock`, or the image build fails (#212)".
3. A mistake a test, a lint rule, or a CI check could catch goes in the eval report as a suggested follow-up, with the check to add. Don't add it to this branch, since a new commit makes the recorded runs stale.
4. A problem with the harness itself, such as a step that was unclear or a hook that got in the way, goes in `learnings.md` under a `harness-mlops` heading, and in the eval report. Name the skill, agent, or hook, and what it should do instead. Don't edit the plugin.

Create `learnings.md` if it doesn't exist. Before adding a line, read the repo's section and its `CLAUDE.md`. Skip a learning either one already has, and delete a line that's no longer true. Keep a repo's section to about 20 lines by dropping the oldest ones that a test or a rule now covers. Never put a secret in it.

Write nothing when nothing would happen again, and say so in one line.

## Report

Add a "Retro" section to the eval report: each learning saved and where, the follow-ups suggested, and the lines deleted.
