# Scouting

Use the `harness-mlops:scout` agent before the interview. It reports what exists, with a file and line for each finding.

## Find

- Location: the files, config, entry points, tests, and docs for the area, plus the repo's `CLAUDE.md`, `AGENTS.md`, and `CONTRIBUTING.md`.
- Data flow: the call chain from the entry point, and the tables, files, services, and config it uses.
- Pattern: the nearest example of the same kind of change, its tests and fixtures, and the helpers to reuse. If the repo has more than one pattern, note each and which is newer.
- Commands: how to install, test, lint, deploy to dev, and run a job. Check the user's `commands.md` first, and their `baselines.md` for a regression job's parameters and known-good runs.
- Learnings: the repo's section of the user's `learnings.md`, if the file exists. Put the ones that apply to this work in `intent.md` under "How this repo does it".
- History: earlier tickets and PRs for the area and what they decided.
- Open PRs: the open and draft PRs that change the same files or the paths the work affects, with their authors and what each one changes there.
- Removals: when the work may delete code, what the issue tracker, Slack, the wiki, and the infra repos say about whether it's still used. The main session searches any of these the scout agent has no tool for.
- Dependencies: when the work removes or upgrades a package, the packages installed outside the lock file, such as in a Dockerfile or a bundle's `environments`. Search their wheels for imports of it too.

## Record

Write the example to follow, the helpers, the files to change, and the commands under "How this repo does it" in `intent.md`. Ask the user about a pattern only when the repo has two and the example doesn't show which one to use.

## A symptom with a fix attached

When the ask names a symptom and the fix for it, test both on the data before the interview. The main session does this, since the scout agent only reads.

1. Measure the symptom the way the user did, and get their number.
2. Try the fix on the data and measure again. If the symptom doesn't change, the fix is wrong.
3. Look for the cause in what the code reads. Profile each input by the groups in the data, such as site, source, and date: its range, units, codes, and missing values.
4. Put the cause right on a copy of the data and measure the symptom again. Give both numbers, and say which rows the cause affects.

The first interview question gives what was found and recommends the work that fixes the cause.
