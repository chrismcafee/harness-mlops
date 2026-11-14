# Code tropes

Patterns that mark code as written by a model. Each one makes the diff longer and the code harder to trust. Read this before writing code, and check the diff against it before each commit.

One of these, once, where the code needs it is fine. A guard on input from outside the program is a real guard. The problem is the pattern used by reflex.

## Match the codebase first

Most of these tropes come from writing code as if the repo were empty. Before the first edit, read the code nearest the change: the module itself, a sibling that does the same kind of thing, and their tests. `intent.md` names the nearest example under "How this repo does it".

- Mirror what's there: names, file layout, how errors are raised and logged, how config is read, how tests and fixtures are built, how strict the types are, and which libraries do which job.
- Use the design patterns the repo already uses. If its loaders are plain functions, write a function. If it has a registry, register with it.
- Search for a helper before writing one, and use the repo's library for a job before adding a dependency.
- The repo's `CLAUDE.md` or `AGENTS.md` and its linter decide style. Where they're silent, the neighboring code decides.
- When the repo's pattern looks wrong, follow it anyway and say so in `build.md`. One PR with two styles is worse than either.

## Comments and docs

| Trope | It looks like | Write instead |
|---|---|---|
| Narration | `# loop over the rows` above a loop, or a docstring that restates the signature | No comment. Comment only what the code can't show, such as a reason or a unit |
| History | "now uses", "no longer", "previously", "as of v4.3", "since #1920", "fixed the bug where" | The current state. Git has the history |
| Notes to the reviewer | "Added per the review", "new helper", "changed to handle the edge case" | Put it in the commit message or the PR |
| A comment that excuses the code | Four lines on how a nested loop works, or `# hacky, but it works` | Refactor first: a clearer name, a smaller function, a simpler branch. Comment what's still unclear after that |
| Uneven effort | A paragraph on a getter, and nothing on the tricky join | Spend the words where a reader would get stuck |

## Error handling

| Trope | It looks like | Write instead |
|---|---|---|
| A guard that can't fail | `try` around code that can't raise, a `None` check on a value the caller always sets, a type check inside an internal helper | Trust the code's own contracts. Validate at the edge, where data comes in |
| Catch everything | `except Exception:` that logs a warning and returns `None`, an empty list, or a default | Catch the one error that's expected, and let the rest raise |
| Fake handling | A catch block that logs, after which the function still reports success | Raise, or return a result the caller has to check |
| Silent default | `row.get("dose", 0)`, chained `.get()` fallbacks, `or {}` on data that should be there | Fail on the missing field. A default turns bad data into wrong results |
| A fallback nobody asked for | A second code path "in case" the first fails, such as an old API, a retry, or a cache | One path. Add a fallback when the intent asks for one |
| Fixing the symptom | A patch where the error shows up: a caller special-cases a bad value, or a test's expected value changes | Fix where the bad value starts |

## Structure

| Trope | It looks like | Write instead |
|---|---|---|
| Early abstraction | A base class, factory, registry, or strategy with one implementation | The plain function. Abstract at the second or third real case |
| Single-use pieces | A constant or a helper used once, far from its one use | Inline it |
| A reinvented helper | A new `parse_date` when the repo has one | The existing helper. Extend it if it falls short |
| The same knowledge twice | A regex, a column list, or a threshold copied into a second file | One definition, imported |
| Options nobody asked for | A flag, a parameter, or a config key for a case the intent doesn't have | Leave it out |
| A compatibility shim | The old name kept as an alias, a re-export, or a deprecated wrapper after a rename, when nothing outside the repo uses it | Change every caller and delete the old name |
| Code in the wrong place | An import inside a function, a constant below its use, a helper in the file that happened to be open | Where the repo puts that kind of thing |

## Scope

| Trope | It looks like | Write instead |
|---|---|---|
| Drive-by changes | Reformatting, renaming, or rewriting code the task doesn't touch | Leave it. A real fix nearby goes in its own `drive-by fix:` commit |
| Deleting what isn't understood | A comment or a branch removed because its reason wasn't clear | Find the reason with `git log` or `git blame` first |
| Dead code left behind | The old implementation next to the new one, unused imports and parameters, commented-out blocks | Delete it in the same commit |
| A stub that looks finished | A typed function with a docstring whose body is `pass`, a log line, or a made-up return value | Finish it, or don't add it |
| A made-up API | An import, function, or argument that doesn't exist in the installed version | Check it: open the source or the docs, and run it |
| Extra files | A scratch script, a `SUMMARY.md`, or a second README nobody asked for | Only the files the change needs. A script that checked the work goes in `checks/` in the branch's folder |
| A silenced checker | `# type: ignore`, `Any`, a cast, or `# noqa` added to get a clean run | Fix the type. If the checker is wrong, say why on the same line |

## Tests

| Trope | It looks like | Write instead |
|---|---|---|
| A test that mirrors the code | The expected value is computed by the same logic as the code under test | A value worked out by hand or taken from a known-good run |
| Testing the mock | Everything is mocked, and the assertions are that the mocks were called | Real inputs and an assertion on the output. Mock only what's slow or outside the process |
| Happy path only | One test with clean input | The cases the intent names, plus an empty, a missing, and a wrong-type input where they can happen |
| Tied to the implementation | Assertions on private names, call order, or log text | Assertions on behavior a caller can see |
| A weakened check | `assert result is not None`, a wider tolerance, or `xfail`, added to turn a red test green | Fix the code. Existing tests are locked once there's recorded evidence |

## Data and pipelines

| Trope | It looks like | Write instead |
|---|---|---|
| Row by row | A Python UDF, `collect()`, or `toPandas()` for work that native Spark or SQL functions do | The native function |
| A full scan | A window or a join over the whole table with no partition filter | Filter on the partition first |
| One query per item | A query inside a loop | One query for the batch |
| A hidden schema change | A cast or a default that lets a changed column through | Fail and report the change |

## Before the code

- Running with an assumption. When the intent leaves something open, write the assumption in `build.md` and build on the most reasonable reading. Don't build a feature on a guess nobody can see.
- Agreeing with a wrong check. When a check or a test is wrong, leave it, keep building, and report it.
- A thousand lines for a hundred. If the diff is much bigger than the change the intent describes, look for the trope that made it so.

## Sources

- Anaconda, [Deslopping AI, Part 1: Code](https://www.anaconda.com/blog/deslopping-ai-code)
- Addy Osmani, [The 80% Problem in Agentic Coding](https://addyosmani.com/blog/the-80-problem-in-agentic-coding/), which reports Andrej Karpathy's list of agent failures
- funsize_engineer, [Signs of AI Code](https://dev.to/funsize_engineer/signs-of-ai-code-48jd)
- radpdx, [14 patterns AI code generators get wrong](https://dev.to/radpdx/14-patterns-ai-code-generators-get-wrong-and-how-to-catch-them-45l9)
- Anthropic, [prompting best practices for Claude 4](https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/claude-4-best-practices), on tests and hard-coded solutions
- [arXiv 2602.00409](https://arxiv.org/abs/2602.00409), a study of mocking in agent-written tests across 2,168 repos

The rows on compatibility shims, extra files, and notes to the reviewer come from reviews of the harness's own PRs.
