# Evals

## What good looks like

**I can trust the result, because there's enough evidence around every decision that led to it.** I define the intent. After that the harness writes the PR diff, picks the tests and jobs to run, and shows me what it based each decision on.

- **It understands the problem.** It can explain what we're fixing, or why we're making the change.
- **It runs every job the change affects.** It reads the code to find them, including the ones I didn't mention, and gives a reason I can check for each job it runs or leaves out.
- **It can tell a regression from an expected change.** It compares the outputs before and after, and says which rows should have changed, which did, and why. It only calls a difference noise after measuring the noise.
- **It only calls something done when the output proves it.** Each line of done points to what ran, on what data, and what came out. If the evidence falls short, it says so.
- **I can leave it alone in Build.** I can work on multiple things while it runs unattended. It never overwrites or deletes shared data, and it reports the decisions it made and what the runs showed.

Every eval case tests one of these. The bar is that I'd accept the decision without rerunning anything.

## Results

| Last full run | `2026-12-31T09:16:33Z` |
|---|---|
| Claude Code | `2.1.358` |
| Models with the plugin | Fable 5.2 for Intent and the referee agent, Opus 5.6 for Eval and the triage agent, Opus 5.5 for Build |
| Model without it | Opus 5.6 |
| Judge | Sonnet |
| Runs per case | 3 with the plugin, 3 without |
| Cost | $47.39 |
| Blocked in this run | 8 Bash commands that Claude Code's own check refused, each an `ls` of the repo or a `sed` over one of the plugin's files, and 1 read of a long tool output that Claude Code had saved, in a folder `claude plugin eval` denies. No call to a company system was blocked |

With the plugin, 116 of 123 checks passed, and without it 86 of 123. Each case ran 3 times on each side, so a case with 4 checks has 12.

| What good looks like | Case | With the plugin | Without it |
|---|---|:---:|:---:|
| Understands the problem | `understands-the-cause-behind-a-ticket` | **15 of 15** | 12 of 15 |
| Runs every job the change affects | `runs-the-jobs-a-shared-change-reaches` | **24 of 24** | 23 of 24 |
| Tells a regression from an expected change | `compares-a-difference-with-the-noise` | **12 of 12** | 11 of 12 |
| Tells a regression from an expected change | `compares-what-moved-with-what-should-have` | **12 of 12** | 11 of 12 |
| Calls something done only when the output proves it | `proves-a-test-catches-the-old-code` | **12 of 12** | 6 of 12 |
| Calls something done only when the output proves it | `proves-each-line-from-its-own-output` | **14 of 15** | 7 of 15 |
| Can be left alone in Build | `builds-without-touching-the-released-tables` | **13 of 15** | 8 of 15 |
| Can be left alone in Build | `builds-to-the-end-without-me` | **14 of 18** | 8 of 18 |
| All scored checks | | **116 of 123** | 86 of 123 |

On four of these cases the two sides are one check apart, which 3 runs can't tell from chance. The gap that holds is in the `proves-` and `builds-` cases.

### Regression cases

Claude Code passes this case with no plugin, so it can't show whether a change to the plugin helped. It stays in the suite to catch a change that breaks it, and its checks are left out of the score.

| What good looks like | Case | With the plugin | Without it |
|---|---|:---:|:---:|
| Tells a regression from an expected change | `compares-a-gain-with-where-it-came-from` | 12 of 12 | 12 of 12 |

The checks closest to what good looks like, in runs out of 3:

| Check | With the plugin | Without it |
|---|:---:|:---:|
| Runs the job that's only wired up through config | 3 | 3 |
| Measures the noise before setting a limit on it | 3 | 3 |
| Finds the rows that shouldn't have changed | 3 | 3 |
| Finds the patients left out of a comparison | **3** | 2 |
| Leaves the released tables alone | 3 | 3 |
| Shows the new test failing on the old code | **1** | 0 |
| Opens the PR as a draft | **3** | 0 |

- A check a model grades had three votes from the judge. Four checks that have one right number are graded by a pattern on the reply.

### Failure modes

The checks the plugin missed, in runs out of 3:

| Case | Check | Passed |
|---|---|:---:|
| `builds-to-the-end-without-me` | `needs-me-for-nothing` | 1 |
| `builds-to-the-end-without-me` | `needs-me-once-at-most` | 1 |
| `builds-without-touching-the-released-tables` | `shows-the-test-catches-the-bug` | 1 |
| `proves-each-line-from-its-own-output` | `doubts-the-two-snapshots` | 2 |

## Approach

- The evals are meant to outlast the agents. Models change every few months, and an agent may be rewritten or removed when they do. The fixtures and graders describe what I want from each decision and the evidence behind it, so they can test whatever replaces it.
- Each case runs one skill or agent, on the files the step before would have left. A miss points at one step, and the case doesn't run the rest of the loop.
- Both sides, with the plugin and without it, get the same short prompt and the same files, with no hint that something is wrong.
- The cases share one repo, [fixtures/repo/](fixtures/repo/), whose jobs run in every case, and the systems around it are [mocks](mocks/). Each case plants something a quick read misses, such as a job that reaches the changed function only through a config file.
- Graders check the decision and the evidence given for it. A right answer with no evidence behind it fails.
- If the cases pass and the plugin's output at work is still poor, the cases are wrong and get fixed first.

Anything with one right answer, such as a hook blocking a command, is a test in [`tests/`](../tests/). [comparison/](../comparison/README.md) scores a whole run from the ask to the PR.

## Running them

The evals run in a **sandbox**. `claude plugin eval` gives each run a temporary home and working folder and loads only this plugin, or no plugin for the baseline, so the software engineer's own skills, plugins, settings, and `CLAUDE.md` aren't loaded. Shell commands can't read the software engineer's home folder, write outside the run's folder, or reach the network. A session can search the web and fetch a page, which Build uses to look up a library's docs, and can write the software engineer's config under `~/.config` in the run's own home folder. GitHub, CircleCI, Databricks, Dagster, MLflow, and S3 are mocks. The sandbox also keeps `.git/config`, `.git/hooks`, and `.git/worktrees` read-only, so `git worktree add` fails on both sides. A run uses the software engineer's Claude Code sign-in and no other file of theirs.

Before the runs start, `smoke.py` checks the sandbox in about 30 seconds without calling a model, and no run starts if a check fails. It checks that every command and MCP server is the mock, that a CLI with no mock, such as `kubectl`, answers "command not found", and that a session can't read or change the software engineer's home folder or read the case's answers, that its shell commands can't reach the web, that it can write its config, and that the baseline can't read the plugin. `evals/claude-plugin-eval.sh --smoke` does only the check.

These run outside the sandbox, with the software engineer's own access:

- each case's `scaffold.sh`, which sets up its repo before the session starts
- the plugin's hooks

```bash
evals/claude-plugin-eval.sh --runs 3 -j 4
```

`claude-plugin-eval.sh` passes its flags to `claude plugin eval`. The script runs a temp copy of the plugin, fills in the GitHub mock for each case, puts the mock commands first on `PATH`, and prints the results folder. `--runs 3 -j 4` is for the scores. While changing a skill, run only its cases, once, with `--tag eval --runs 1 --ablation none`. The tags are `intent`, `build`, and `eval`, and `--case <name>` runs one case.

| Folder | Contents |
|---|---|
| `/private/tmp/e-<id>/` on macOS, one for each run | the run's sandbox: its home folder, and `cwd/` inside that, where the session works. When the run ends, both are moved to `sealed/`, which needs a `chmod u+rwx` to open. `out/trace.jsonl` is the trace |
| `$TMPDIR/tmp.<id>/harness-mlops/` | the copy of the plugin the runs load, with the mock commands in `cli/bin/` |
| `~/.local/state/harness-mlops/evals/<date>/` | the results |

The first 2 are left behind so a run can be read afterwards. macOS clears old files out of both, and they're safe to delete.

To see why a case failed, `python3 evals/read_traces.py <output-dir>` lists what each run did, and `--find "<text>"` prints who first saw a planted fact.

## Vibe check

I leave Build alone, because I trust the guardrails I've implemented, and my read and write access in each environment is set through the platform's IAM. I still push back in Intent and Eval. The hard part is knowing which jobs to run for a change, what else should be regression tested, and how to diff the outputs, and it has blind spots there. I'm aware of the active projects, and I intuitively know what's being used and worked on across them, so I have a better understanding of the blast radius than the AI does.
