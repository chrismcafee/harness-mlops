# harness-mlops

[![act CI: passing](docs/assets/ci.svg)](https://github.com/nektos/act)
[![Claude Code 2.1+](docs/assets/claude-code.svg)](#install)
[![evals: evidence 88%](docs/assets/evals.svg)](#benchmark)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

**Define intent, run several build-eval loops mostly unattended, and review the graded evidence.**

My coding harness for MLOps and platform maintenance, such as writing or fixing data pipelines and the jobs that harmonize data, changing a model's features, training data, or settings, and upgrading the libraries the jobs share. The harness runs the jobs a change affects and grades each output against a known-good run on columns, row counts, values, model metrics, predictions, and run time. Build and Eval run mostly unattended, because the software engineer has already put the time into defining the goal and the checks that prove it. The loop stops when the evidence proves each line of the intent and no check fails because of the build.

The harness is not much more than the prompts I kept repeating, the places I know to check for regressions, and how I scrutinize Databricks job run logs and MLflow metrics against a known-good run, encoded into skills and subagents that the main session orchestrates. I've bundled it as an installable [Claude Code plugin](https://code.claude.com/docs/en/plugins), which I refer to as "the plugin" or "the harness" across my docs.

- In **Intent**, the harness looks up what it can, interviews the software engineer on the rest, and writes what done means.
- In **Build**, the agent works from the approved files and tries everything it can to get past a blocker before it asks for help. It can't change a check or an existing test to get a pass.
- In **Eval**, every check runs, and each affected job runs in dev. A fail the build caused goes back to Build.

## Demo

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/loop-dark.gif">
  <img src="docs/assets/loop-light.gif" alt="Demo of harness-mlops taking one ticket from intent to a PR that's ready for review. A ticket is assigned to Christopher, the software engineer, with a comment from the engineering manager asking for a look. In a terminal, the software engineer runs the harness-mlops intent command with the link copied from the ticket, and Claude Code fetches the ticket from Linear through MCP. The scout agent reads the code, the data, and earlier tickets. Intent asks in the terminal which schema to use, and the software engineer answers. Intent writes intent.md and eval.md, and the software engineer reads both and approves them. The harness starts the build command itself, with the worktree, the branch, the base branch, and the folder those files are in. Build runs unattended. It writes a failing test, then the code that passes it. It pushes the branch, the repo's CI deploys it to dev, and Build opens draft PR #42 with a short description written by Claude. The harness starts the eval command with the same details and the PR number. Eval runs the affected jobs in dev, and the train_model job fails. Eval posts a table of results on the PR, and 2 of 7 checks fail. The PR caused both, by giving one column the wrong type, so the harness starts the build command again with those checks, their output files, and the cause. Build fetches the failed job's log with the Databricks CLI, then fixes the line. The jobs run again, and train_model finishes. One check still fails, because train_model's predictions differ from main's. A reply on the PR quotes that fail and explains that two runs of main differ from each other just as much. The harness asks in the terminal whether to accept that fail. The software engineer reads the reply and answers yes, then spot-checks the feeds that were missing in Databricks, compares the training runs in MLflow, marks the PR ready, and asks platform-team to review it.">
</picture>

## It grades the data and the model

An MLOps change can pass every test and still move the predictions. The harness compares each job's rows, metrics, and predictions with a known-good run, and works out which differences the change was meant to make and which are only the variation between two runs of main. The jobs run on Databricks or Dagster, with metrics in MLflow.

## Evidence for every result

<table><tr><td><em>My goal is a result I can trust, because there's enough evidence around every decision that led to it. I define the intent. After that the harness writes the PR diff, picks the tests and jobs to run, and shows me what it based each decision on.</em></td></tr></table>

Every eval tests some piece of that goal. The full version, [What good looks like](evals/README.md#what-good-looks-like) in the evals README, is *protected from Claude*, since every behavior is downstream of it.

Each check is saved with its command, commit, output, and the tables it read and wrote. A trace logs what the agents did: each tool call, the tokens used, and anything a hook blocked or asked about.

Deterministic code grades each check wherever it can. A command compares the job's output with a known-good run, and the harness refuses a pass outside the agreed bound. The PR's results comment names what decided each row: a test in the repo, CI, a script written for the check, a code search, a dev job, or an LLM judge where nothing can be counted. A script written for a check is saved with its output and shown in the comment. Agents that didn't write the code judge whether that evidence proves each line of the intent. The software engineer reviews the graded evidence, ticks a sign-off box on the comment for each row after opening its output, decides on the fails the build didn't cause, and marks the PR ready.

The harness also breaks the code on purpose, to show that each check can fail.

## The agent can't loosen a check

Hooks lock the intent, the checks, and the existing tests, so an unattended build can't edit them to get a pass. They also ask before a merge or a command that deletes shared data.

## Benchmark

Each harness did the same ML pipeline fix 3 times. The fix needs a library upgrade, and the upgrade changes another job's tables without failing a test. Correctness is the share of 39 hidden checks, 13 for each run, that pass when `check.py` runs them on the code and the tables a run left. Evidence is the share of 33 rubric lines, 11 for each run, that a judge model passes, such as whether the PR shows each check's result and says where each fail comes from.

The evals and the benchmark run in a **sandbox** with mocks of the outside systems.

| Harness | Correctness | Evidence | Cost a run | Minutes a run |
|---|---|---|---|---|
| [harness-mlops](https://github.com/chrismcafee/harness-mlops) | 100% | 88% | $7.84 | 25 |
| [Spec Kit](https://github.com/github/spec-kit) | 92% | 52% | $0.77 | 4 |
| [Compound Engineering](https://github.com/EveryInc/compound-engineering-plugin) | 92% | 55% | $2.87 | 7 |
| Claude Code on Opus 5.5 with no plugin (baseline) | 90% | 64% | $0.49 | 3 |
| [Superpowers](https://github.com/obra/superpowers) | 90% | 55% | $0.52 | 3 |
| [GSD](https://github.com/open-gsd/gsd-core) | 85% | 61% | $6.06 | 6 |

Every harness fixed the missing predictions. Only harness-mlops asked the software engineer what else the fix had to respect before building, and only its runs passed every check.

> [!NOTE]
> I continue to compare against the baseline, which is Claude Code without the plugin. When a new model is released and the baseline scores close to an agent, I may remove that agent's code.

## Known limitations

*Some tickets are more hands-on than others. The LLM gets stuck when there isn't enough context built up around the problem to find the solution, and it takes deep knowledge of the systems to get it unstuck. I'm not trying to blindly swarm agents on tickets overnight, "software factory" style. I codified the steps and checks that work well for me, so I can review the proof instead of the code and be confident in the PR.*

## Install

Requirements:

- Claude Code 2.1 or later
- git 2.36 or later, and Python 3
- The GitHub MCP server, connected under the name `github`
- For stacked PRs, `gh` with `gh-stack`: `gh extension install github/gh-stack`

```bash
claude plugin marketplace add chrismcafee/harness-mlops
claude plugin install harness-mlops@harness-mlops-dev
```

Then start `claude` and run `/harness-mlops:setup`, which asks for the issue tracker, the CLI profiles, and which data is shared, and saves the answers in `~/.config/harness-mlops/`.

## Usage

Start `claude` in a repo. To run several changes at once, use an orchestrator that gives each one its own worktree and session, such as Orca, Infinitary, or herdr with firstmate.

| Step | The software engineer types |
|---|---|
| Define the intent | `/harness-mlops:intent <ticket link>` |
| Approve the goal and its checks | `approved`, and build and eval run on their own |
| See where it stands | `/harness-mlops:eval is this branch ready?` |
| Decide on the fails the PR didn't cause | `accept both` |
| Finish | `mark #42 ready` |

The slash commands are optional. Pasting a ticket's link or describing a bug starts Intent too.

## Documentation

- [Workflow](docs/workflow.md): each stage, step by step
- [Examples](examples/README.md): one change, from bug report to PR
- [Architecture](docs/architecture.md): guardrails, skills, agents, and memory
- [Troubleshooting](docs/troubleshooting.md): stuck checks and denied edits
- [Setup](docs/setup.md): updates, config, and permission prompts
- [Evals](evals/README.md): what good looks like, and the results
- [Comparison](comparison/README.md): the benchmark's task and checks
- [.claude/rules/](.claude/rules/): guidelines for Claude when it works on this repo
- [Writing style](skills/build/references/writing-style.md): how the harness writes, with [my catalog of AI patterns](skills/build/references/unlisted-patterns.md) to avoid

## License

[MIT](LICENSE)
