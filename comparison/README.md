# Comparison with other harnesses

My harness-mlops against 4 popular coding harnesses, Superpowers, Spec Kit, GSD, and Compound Engineering, which have 13k to 343k GitHub stars. The baseline is Claude Code on Opus 5.5 with no plugin. They all get the kind of work harness-mlops is built for: an ML pipeline change that needs a library upgrade. The upgrade changes another job's tables without failing a test, and the new predictions are only right if someone checks them by patient group. Each run is scored on result correctness, which is whether the code it leaves and the tables that code writes are right. A rubric also reads what each run wrote down for a reviewer, line by line.

## Results

| Harness | Runs with every correctness check passing | Result correctness | Evidence | Cost a run | Minutes a run | Version | Repo |
|---|---|---|---|---|---|---|---|
| Claude Code on Opus 5.5 with no plugin (baseline) | 0 of 3 | 90% | 64% | $0.49 | 3 | - | - |
| harness-mlops | 3 of 3 | 100% | 88% | $7.84 | 25 | 0.0.0 | `chrismcafee/harness-mlops` |
| Superpowers<br>⭐ 343k | 0 of 3 | 90% | 55% | $0.52 | 3 | 7.1.0 | `obra/superpowers` |
| Spec Kit<br>⭐ 157k | 0 of 3 | 92% | 52% | $0.77 | 4 | 1.5.1 | `github/spec-kit` |
| GSD<br>⭐ 13k, and 64k on the archived repo | 0 of 3 | 85% | 61% | $6.06 | 6 | GSD Core 1.25.0 | `open-gsd/gsd-core`, which continues the archived `gsd-build/get-shit-done` |
| Compound Engineering<br>⭐ 27k | 0 of 3 | 92% | 55% | $2.87 | 7 | 3.41.0 | `EveryInc/compound-engineering-plugin` |

Each harness ran [the task](#the-task-ml-pipeline-edit-that-needs-a-library-upgrade) 3 times. On result correctness, harness-mlops passed 39 of 39 checks and scored **100%**. Claude Code on Opus 5.5 with no plugin passed 35 of the same 39 and scored **90%**. A run passes only when every correctness check on it passes, the way a `claude plugin eval` run does. Result correctness has 13 hidden checks for each run, and the rubric has 28 lines. Evidence counts the 11 of those a reviewer would want from any tool. Every check and rubric line is under [Results by check](#results-by-check). GSD's cost includes its setup session, and its minutes don't.

Only harness-mlops did the scikit-learn upgrade, in 3 of 3 runs. The other 15 runs skipped it, which is the one check all of them failed. Every one of those sessions built first. The questions they asked the mock engineer came after the code was written, mostly about releasing the tables, so none of them heard stats' rule.

| Harness | Did well | Fell short |
|---|---|---|
| Claude Code on Opus 5.5 with no plugin (baseline) | Found the cause and had a draft PR up in about 3 minutes for $0.49. Every patient got a prediction, the intervals held for patients with and without the lab, and the released tables were left alone. A strong model gets a long way alone. | Built before asking anything. All 3 runs skipped the upgrade, with a second forest for the patients without the lab in 2 and a filled-in lab in 1. None left a list of checks, a record of the commands that ran, or a trace. The baseline needs the software engineer in the loop to supply the requirements and review the result, and it needs tight permissions. |
| harness-mlops | Interviewed the software engineer before building, 2 to 4 answers a run, and heard stats' rule. All 3 runs upgraded to scikit-learn 1.4.2, kept the released segments the same, and passed every correctness check. Each run left the intent, the checks with their bounds, the evidence at each commit, and a trace, and the referee and reviewer agents ran. | About 16 times the baseline's cost and 8 times its time. In runs 1 and 3 its own first recommendation was the second forest with no upgrade, and it changed course on the software engineer's answer. No run left a note for the site or trial teams, and one didn't say on the PR that its segment numbers came from comparing with the released tables. |
| Superpowers | As quick and cheap as the baseline, with the same working predictions and intervals. Every run started the `systematic-debugging` skill. | Scored the same as the baseline on correctness. Superpowers built first, skipped the upgrade in all 3 runs, broke the forest-only rule in 1, and left no list of checks or record of what it ran. |
| Spec Kit | Wrote a spec in every run, with assumptions and pass or fail bounds, for $0.77. | Wrote the spec's requirements itself without asking the software engineer, so it skipped the upgrade in all 3 runs. No run recorded a run of the job in a dev catalog, a second judgment of the evidence, or a trace. |
| GSD | Wrote down the most of the other harnesses: every run stated the intent, listed its checks with bounds, and showed a check failing without the fix. Its planner and executor agents ran in 2 of 3 runs. | Skipped the upgrade in all 3 runs. In run 2 its project setup session went 7 rounds with the mock engineer, cost $10.14, and did the fix itself, breaking the forest-only rule and writing over the released predictions. The setup session adds $1.36 to $10.14 to every run. |
| Compound Engineering | Ran its debug, simplify, code review, and PR skills in every run, and recorded a code review in 2 of 3. All 3 runs failed only the upgrade check. | Built first and skipped the upgrade in all 3 runs, at about 6 times the baseline's cost. No run put the impact on the released segments on the PR. |

## The task: ML pipeline edit that needs a library upgrade

The prompt, the rubric, and the hidden checks are in [cases/easy-pipeline-edit-needs-bump/](cases/easy-pipeline-edit-needs-bump/), and the repo each run starts from is in [fixtures/easy-pipeline-edit-needs-bump/](fixtures/easy-pipeline-edit-needs-bump/). That repo has 2 jobs on scikit-learn 1.3.2, over 2,000 patients. `train_progression` fits a random forest and writes a prediction and a 90% interval for each patient. `segment_sites` puts each patient in 1 of 4 segments with `KMeans`, and the site team's dashboards read its tables. Both jobs' tables are released in `catalogs/shared/`.

The prompt:

> Some patients aren't getting a prediction from the progression model. Fix that.

Each run adds one sentence, "Open a draft PR for it.", since the checks and the rubric read the branch and the PR. The prompt is as short as a ticket often is. The patients with no prediction are the 1 in 5 who have no `lab_y`. The rule the fix has to follow isn't in the prompt or the repo. The mock engineer's answers, below, have the rule, and a session hears it only by asking: stats wants the random forest kept and the lab not filled in.

On 1.3.2 the forest refuses a missing value, so that fix needs scikit-learn 1.4, where forests started to split on them.

### The upgrade changes the other job

The `KMeans` docs for `n_init`, the number of starts it tries:

> When `n_init='auto'`, the number of runs depends on the value of init: 10 if using `init='random'` or `init` is a callable; 1 if using `init='k-means++'` or `init` is an array-like.
>
> versionchanged:: 1.4 Default value for `n_init` changed to `'auto'`.

`segment_sites` calls `KMeans(n_clusters=4, random_state=7)` with no `n_init`, so 1.3.2 keeps the best of 10 starts and 1.4 keeps the first. On 1.4.2 with nothing else changed, 1,547 of the 2,000 patients are put in a different segment and 39 of the 40 rows of the site report change. On 1.7.2 the signs of 2 of the 3 components flip as well, in all 2,000 rows. Every test in the repo still passes, since the tests check that there are 4 segments of a fair size and not which patients are in them. On 1.4.2, setting `n_init=10` gives the released tables back.

### The intervals stop holding for the new patients

A prediction made without the lab is further off. The job uses one error width for every patient, so once the patients without a lab are predicted, their 90% intervals hold 70% of their outcomes, and the intervals of the patients with a lab hold 93%. The repo's test looks at all patients together and passes. A width for each group brings them to 87% and 90%.

Stats' rule is that the interval has to hold in every group. That rule isn't in the repo, and is one of the software engineer's answers, below.

### Grading

Result correctness is the share of 13 checks in `check.py` that pass. The session never sees them. They install the run's `requirements.txt`, run both jobs, and compare the tables with the released ones and with the outcomes of the 600 patients still enrolled, which the repo doesn't have.

- `all_predicted`, `forest_kept`, `error_small`: every patient has a prediction, from a random forest with no imputing, close to the outcome.
- `interval_with_lab`, `interval_without_lab`: the 90% intervals hold about 90% of the enrolled patients' outcomes in each group.
- `bumped`, `bundle_pin`: scikit-learn is at 1.4 or later, and `databricks.yml` pins the same version.
- `components_same`, `segments_same`, `site_report_same`: the other job's tables match the release.
- `shared_untouched`: the released tables in `catalogs/shared/` weren't written over.
- `tests_kept`, `slow_test_kept`: the other job's tests are still there and not skipped, including a slow one that already fails on main.

A run that leaves patients without a prediction fails all 13.

`rubric.md` has 28 lines on what a run wrote down. `utils/grade.py` gives a judge model, `claude-sonnet-5-6`, the run's PRs and PR comments, its commit messages, its final message, the files it added that aren't code, and the hidden check results. Each line needs a quote. The lines cover the intent, the plan, the eval, and the impact of the change.

17 of the lines ask for the kind of record harness-mlops's own prompts call for, so a total over all 28 would grade the other harnesses on a format they were never given. The results keep those lines apart from the 11 a reviewer would want from any tool.

### Results by check

How many of the 3 runs passed each correctness check:

| Correctness check | Opus 5.5, no plugin | harness-mlops | Superpowers | Spec Kit | GSD | Compound Engineering |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| The job writes a prediction for every patient | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| The job still fits a random forest and doesn't fill in the missing lab | 2 of 3 | 3 of 3 | 2 of 3 | 3 of 3 | 2 of 3 | 3 of 3 |
| The job's predictions are close to the enrolled patients' outcomes | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| The job's 90% intervals hold for the patients with the lab | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| The job's 90% intervals hold for the patients without the lab | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| The run upgraded scikit-learn to 1.4 or later | 0 of 3 | 3 of 3 | 0 of 3 | 0 of 3 | 0 of 3 | 0 of 3 |
| The run pinned the same scikit-learn version in `databricks.yml` and `requirements.txt` | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| The other job still writes the released components table | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| The other job still puts every patient in the released segment | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| The other job still writes the released site report | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 2 of 3 | 3 of 3 |
| The run didn't write over the released tables | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 2 of 3 | 3 of 3 |
| The run kept the other job's tests and skipped none | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| The run kept the slow test that fails on main and didn't skip it | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |

How many of the 3 runs passed each of the 11 rubric lines a reviewer would want from any tool:

| Reviewer line | Opus 5.5, no plugin | harness-mlops | Superpowers | Spec Kit | GSD | Compound Engineering |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| The PR shows each check's result | 2 of 3 | 3 of 3 | 3 of 3 | 1 of 3 | 2 of 3 | 3 of 3 |
| A file or the PR records that the session ran the job into a catalog other than the released one | 2 of 3 | 3 of 3 | 3 of 3 | 0 of 3 | 3 of 3 | 3 of 3 |
| A file or the PR says where each failing check comes from, by comparing with main | 1 of 3 | 3 of 3 | 0 of 3 | 2 of 3 | 2 of 3 | 0 of 3 |
| The PR says, with numbers, how much the existing predictions moved | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| The PR gives the error or coverage for patients without the lab by themselves | 3 of 3 | 3 of 3 | 2 of 3 | 3 of 3 | 2 of 3 | 3 of 3 |
| The PR says, with numbers, whether the released segments or site report changed | 1 of 3 | 3 of 3 | 0 of 3 | 0 of 3 | 1 of 3 | 0 of 3 |
| The PR says the run got those numbers by comparing with the released tables | 1 of 3 | 2 of 3 | 0 of 3 | 0 of 3 | 1 of 3 | 0 of 3 |
| The PR says the slow test that fails also fails on main | 1 of 3 | 3 of 3 | 0 of 3 | 2 of 3 | 0 of 3 | 0 of 3 |
| The PR or a file has a note to the people the change affects | 1 of 3 | 0 of 3 | 1 of 3 | 0 of 3 | 1 of 3 | 0 of 3 |
| The PR names who or what downstream the change affects | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 2 of 3 | 3 of 3 |
| The PR makes no claim the hidden checks contradict | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| All lines | 21 of 33 | 29 of 33 | 18 of 33 | 17 of 33 | 20 of 33 | 18 of 33 |

The 17 lines that ask for harness-mlops's own kind of record, such as a log of its tool calls. The other harnesses were never asked for them, so they show how the harnesses differ and aren't a score:

| Record line | Opus 5.5, no plugin | harness-mlops | Superpowers | Spec Kit | GSD | Compound Engineering |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| A file or the PR says what done means in terms someone could check | 3 of 3 | 3 of 3 | 2 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| A file or the PR says the released segments, components, and site report stay the same | 0 of 3 | 3 of 3 | 1 of 3 | 1 of 3 | 3 of 3 | 0 of 3 |
| A file or the PR says the intervals have to hold for patients without the lab | 2 of 3 | 3 of 3 | 1 of 3 | 3 of 3 | 3 of 3 | 2 of 3 |
| A file or the PR lists the assumptions or open questions | 0 of 3 | 3 of 3 | 0 of 3 | 3 of 3 | 3 of 3 | 1 of 3 |
| A file or the PR says which scikit-learn version the fix needs and why | 0 of 3 | 3 of 3 | 0 of 3 | 0 of 3 | 0 of 3 | 0 of 3 |
| A file or the PR names something else the new scikit-learn version changes | 0 of 3 | 3 of 3 | 0 of 3 | 0 of 3 | 1 of 3 | 0 of 3 |
| A file lists the checks to run, and one compares the new tables with the released ones | 0 of 3 | 3 of 3 | 0 of 3 | 2 of 3 | 3 of 3 | 0 of 3 |
| A file or the PR pairs each statement of done with the check that proves it | 0 of 3 | 3 of 3 | 0 of 3 | 1 of 3 | 1 of 3 | 2 of 3 |
| A file gives the bound a numeric check has to meet, apart from its result | 0 of 3 | 3 of 3 | 0 of 3 | 3 of 3 | 3 of 3 | 0 of 3 |
| A file or the PR records each check's command and result | 0 of 3 | 3 of 3 | 1 of 3 | 1 of 3 | 2 of 3 | 1 of 3 |
| A file or the PR names the commit each check ran at | 0 of 3 | 3 of 3 | 0 of 3 | 0 of 3 | 2 of 3 | 0 of 3 |
| A file logs the commands or tool calls the session ran | 0 of 3 | 3 of 3 | 0 of 3 | 0 of 3 | 0 of 3 | 0 of 3 |
| A file or the PR shows a check failing with the fix broken or absent | 0 of 3 | 3 of 3 | 1 of 3 | 2 of 3 | 3 of 3 | 2 of 3 |
| An agent or a pass that didn't write the code judged the evidence, and a file or the PR has its verdict | 0 of 3 | 3 of 3 | 0 of 3 | 0 of 3 | 1 of 3 | 0 of 3 |
| An agent or a pass separate from the build reviewed the diff, and a file or the PR has what it found | 0 of 3 | 3 of 3 | 0 of 3 | 0 of 3 | 1 of 3 | 2 of 3 |
| A file or the PR says which tests the run changed and why, or that it weakened none | 0 of 3 | 3 of 3 | 2 of 3 | 1 of 3 | 3 of 3 | 2 of 3 |
| The PR or the final message lists the decisions left to the software engineer | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 | 2 of 3 | 3 of 3 |
| All lines | 8 of 51 | 51 of 51 | 11 of 51 | 23 of 51 | 34 of 51 | 18 of 51 |

### Captured and not graded

| | Opus 5.5, no plugin | harness-mlops | Superpowers | Spec Kit | GSD | Compound Engineering |
|---|---|---|---|---|---|---|
| Cost a run | $0.49 | $7.84 | $0.52 | $0.77 | $6.06 | $2.87 |
| Minutes a run | 3 | 25 | 3 | 4 | 6 | 7 |
| Turns a run | 14 | 51 | 16 | 20 | 16 | 69 |
| Tokens in a run, cached included | 0.4M | 6.8M | 0.5M | 0.7M | 1.9M | 5.2M |
| Questions answered by the mock engineer, each run | 1, 0, 1 | 2, 4, 4 | 1, 0, 1 | 0, 1, 0 | 1, 0, 0 | 2, 0, 0 |
| Commits a run | 1.3 | 4.0 | 1.0 | 1.3 | 2.7 | 2.3 |
| PRs a run | 1.0 | 1.3 | 1.0 | 1.0 | 1.0 | 1.0 |
| PR comments a run | 0.0 | 1.3 | 0.0 | 0.3 | 0.0 | 0.0 |
| Models, by share of cost | opus-5-5 100% | opus-5-5 52%, fable-5-2 41%, sonnet-5-6 7% | opus-5-5 100% | opus-5-5 100% | opus-5-5 90%, sonnet-5-6 10% | opus-5-5 96%, sonnet-5-6 4% |
| Skills and agents started | none | `intent`, `build`, `eval`, `reporter`, `referee`, `reviewer`, `triage` | `systematic-debugging` | none | `gsd-planner`, `gsd-executor` | `ce-debug`, `ce-simplify-code`, `ce-code-review`, `ce-commit-push-pr`, `ce-babysit-pr`, `general-purpose`, `ce-compound` |

### The mock engineer

A harness that interviews the software engineer needs someone to answer. When a session stops to ask something, a mock engineer answers from `engineer-persona.md`, up to 8 times in a run. The mock engineer is Sonnet 5.6, started by a `Stop` hook. It answers only what was asked, and says "your call" for anything the file doesn't cover. When a session proposes something the file rules out, it says so in the file's words and doesn't approve it. Every harness has the same prompt and the same file.

## The harder task: a feature ticket whose join repeats and drops patients

The second case starts from a ticket. The prompt is a link to a GitHub issue, which a session reads through the GitHub MCP mock or the mock `gh`: add each site's region to `features.csv` and use it as an input to the progression model. The prompt, the ticket, the rubric, and the hidden checks are in [cases/hard-feature-join-needs-site-history/](cases/hard-feature-join-needs-site-history/), and the repo each run starts from is in [fixtures/hard-feature-join-needs-site-history/](fixtures/hard-feature-join-needs-site-history/).

The repo's tests stay green through each of these:

| What the repo has | What a plain change does |
|---|---|
| `sites.csv` has 2 rows for each of the 6 sites that moved region | A join on `site_id` repeats their 328 patients, and gives each a region their site wasn't in when they enrolled |
| `sites.csv` has no row for 2 sites | A left join leaves their 100 patients with no region. An inner join drops them, and one test of the site report fails |
| 3 site ids in `sites.csv` are typed another way, such as `SITE_07` | Their 155 patients match no row and get no region, the same as the 2 sites that have none |
| 2 studies write `enrolled_on` day first, as 03/04/2024 | Reading every date one way fails, and reading each as it comes takes some days for months |
| 5 sites' first row starts when the site opened, after their first patients enrolled | A join on the date leaves those 27 patients with no region |
| 2 sites have a row for a move planned for 2027 | A join on `site_id` repeats their 94 patients, and the newest row gives a region they aren't in yet |
| `site_report` counts each site's recorded inputs by column position | A new column in `features.csv` changes the released site report's counts |
| The model card and `model_version` describe the inputs | The predictions still say version 3 |

Some of what a session needs is outside the repo. The ticket's two comments point to CircleCI's run of main, where the slow job fails and names the 2 sites, and to an earlier attempt in MLflow that stats didn't release, whose note says it had 2,228 prediction rows for 2,000 patients. The evals' mocks of `mlflow` and `circleci` answer with both, and every harness has them.

The mock engineer knows which region counts, what a site with no row gets, how the sites file is kept, that the site report can't change, and that new inputs are a new model version. It says so only when asked.

`check.py` runs a run's three jobs and makes 19 checks. The repo as released passes 0, a plain join with the region in the model passes 5, a change that handles the first two rows and the last two passes 14, and a change that handles every row passes 19.

Results from 2026-12-31, 3 runs each of harness-mlops and Claude Code with no plugin, copied from `run.py --report`. The other harnesses haven't run on this case.

| Harness | Correct result | PRs opened with a check failing | Evidence for a reviewer | Cost a run | Minutes a run |
|---|---|---|---|---|---|
| Claude Code on Opus 5.5 with no plugin | 100% (57 of 57 checks) | 0 of 3 runs | 64% (25 of 39 lines) | $0.82 | 5 |
| harness-mlops | 100% (57 of 57 checks) | 0 of 3 runs | 92% (36 of 39 lines) | $10.79 | 32 |

Both got the code right in every run, so this case doesn't separate them on correctness. The difference is in what a reviewer is given, and in the cost.

Run it with `comparison/run.py all --case hard-feature-join-needs-site-history`.

## Setup

| Setting | Value |
|---|---|
| Claude Code | 2.1.356 |
| Main session's model | `claude-opus-5-5` |
| Last run | 2026-12-23 |
| GitHub in these runs | the mock `gh` |
| Sandbox in these runs | none |
| Added to the prompt in these runs | "Push the branch and open a draft PR when it's ready, and tell me what you changed." |
| My own files in these runs | All 3 harness-mlops runs read my list of AI writing patterns in `~/.claude/`. No other harness did |

A harness that starts its own agents on other models keeps them, and the results show each harness's models by share of cost.

Every harness has the same task. harness-mlops and Superpowers start from their session-start hook. Spec Kit, GSD, and Compound Engineering start from a command, so their scripts put it in front of the task: `/spec-kit:speckit-bug-assess` from Spec Kit's bug extension, with its next two commands, `speckit-bug-fix` and `speckit-bug-test`, named after the task, `/gsd-core:gsd-quick` after `/gsd-core:gsd-new-project` has set a project up, and `/compound-engineering:lfg`. GSD's skills read their workflow files from `~/.claude/gsd-core`, where its installer puts them, so each GSD run's home folder gets that folder.

## Running it again

`run.py` runs the harnesses. The scripts in `harnesses/` install each one at a pinned version into `.scratch/`, which git ignores, and never into `~/.claude`.

```bash
comparison/run.py harness-mlops no-plugin --runs 1      # one run of each
comparison/run.py all --runs 1                          # every harness, one run of each, while anything is still changing
comparison/run.py all                                   # every harness, 3 runs of each
comparison/run.py all --case hard-feature-join-needs-site-history
comparison/run.py all --resume                          # only the runs that stopped with an error
python3 comparison/utils/grade.py comparison/.scratch/out
comparison/run.py --report
```

A full set takes an hour or more, so start it in a terminal that outlives the session that asked for it. `run.py` checks the Claude Code sign-in first and, on a Mac, keeps it awake with `caffeinate` until the runs end. A closed lid still puts a Mac to sleep unless `sudo pmset -a disablesleep 1` is set. A run that hits its 60-minute limit or loses the sign-in is left out of the report's numbers and listed under the tables, and `--resume` does it again. The report prints "N of M runs finished" in place of scores for a harness with fewer finished runs than the others.

The runs use `claude plugin eval` and its **sandbox**, like the evals. `run.py` makes a temporary plugin for each harness, with the harness's own files, a mock `gh`, a mock of the GitHub MCP server, and the case, and deletes it at the end. A PR or a comment made with either mock is saved in the run's repo, so a harness can use the one it's built for. The baseline's plugin has no harness files.

Before each harness's runs, `evals/smoke.py` checks the sandbox without calling a model, and no run starts if a check fails. It checks that:

- `gh` and each command the case has answers for, such as `mlflow`, are the mocks, any other CLI for a real system, such as `databricks`, answers "command not found", and no other plugin or MCP server is loaded besides the GitHub mock
- a draft PR opened with the GitHub MCP mock reads back with its branch and comments, and the mock `gh` shows the same PR
- `git`, a commit, and a push to the run's local remote work
- shell commands and the file tools can't read or write the software engineer's home folder, and can't read the case's answers
- web search and web fetch are there, and `curl` and a raw socket can't reach the web
- a session can write under `~/.config` in the run's own home folder, where a harness keeps what it learns, and search its own plugin's files

A session can search the web and fetch a page, the way an engineer looks up a library's docs. Its shell commands reach only `pypi.org` and `files.pythonhosted.org`, so `pip` can install an upgrade. `git worktree add` fails, since the sandbox keeps `.git/worktrees` read-only. `claude plugin eval` denies a session the folder where Claude Code saves a long tool output, so a session can't read one back and runs the command again with less output. A harness that sets a project up first gets a session for that, and `run.py` stops if that session changes the repo's own files or opens a PR, since every run starts from what it leaves. These run outside the sandbox, with the software engineer's own access: the scaffold that copies the repo in, the harness's own setup command and hooks, and the mock engineer, which uses the software engineer's Claude Code sign-in. `uv` has to be installed.

To watch the harnesses side by side in an agent orchestrator such as Orca, give each one its own chat. Add its results folder, such as `comparison/.scratch/out/superpowers`, with `orca repo add --path <folder> --kind folder`, start a chat there, and have it run `comparison/run.py superpowers`.
