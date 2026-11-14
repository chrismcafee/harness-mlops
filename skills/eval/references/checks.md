# Checks

Every recorded run says what decided its result, so a reviewer can tell a check that code decided from one a model read. The results comment shows it in the Checked by column.

| `--how` | What decided the result | Also record |
|---|---|---|
| `test` | A test in the repo, new or already there | `--test` with its full name, such as `tests/test_loader.py::test_no_schema_loads_every_row`, and `--command` |
| `ci` | The PR's own CI checks | `--ci-pr <PR>` |
| `script` | A script or query written for this check | `--script <file>` and `--output <file>` |
| `search` | A `grep` or other search of the code, such as no caller left of a removed function | `--test` with the pattern, `--command`, and `--output` |
| `job` | A dev job's own result or logged metric | `--job`, `--url`, and `--metric` for a number |
| `judge` | A model read the output and decided | `--output` with what it read, and a private note with the reason |

- Decide a check with code wherever code can. Use `judge` only when nothing can be counted or compared, such as whether a docstring says what a function skips. When a `judge` check could be a count or a comparison, write the script and record it as `script`.
- `--exercises` says in a few words what the test or script runs and compares, such as "loads a fixture feed that has no schema". Add it to every `test` and `script` run.

## A test or script written for a check

Anything written to check the work is evidence, whether it stays in the repo or not.

- A test that belongs in the repo is committed, and recorded as `test` by its name.
- A script that isn't part of the change stays out of the commit. Write it to a file in the branch's folder, under `checks/`, run that file, and record the same file with `--script` and what it printed with `--output`. The script and its output are copied to `out/` beside `evidence.nt`.
- The builder agent lists the scripts it left in `checks/` in its report. Run each again in Eval and record it, since a result from Build isn't evidence until it's recorded.
- Never record a result from a script that wasn't saved, or from a command typed inline and lost.
- The comment shows the first 60 lines of each script in a collapsed block. A script with a local path or a name in it is listed there and not shown, so read tables and paths from arguments.

## Sign-off

Under the table, the results comment has a box for each pass and fail. A box has its row's number in the table and the first words of the check. The user ticks a box on GitHub after opening the run or output behind the row and checking it against "What the run showed", which a model wrote.

- Only the user ticks a box, on the PR. Never tick one, and never edit the comment's file.
- `harness-evidence comment` keeps the ticks that are on the PR and clears a box when its check has a new run. It prints the boxes still open.
- Put the open boxes in the eval report under what's waiting on the user. The PR isn't ready to mark while one is open.
