# Workflow

The files from one change are in [examples/](../examples/README.md).

## Diagram

```mermaid
flowchart TD
    accTitle: harness-mlops loop
    accDescr: The software engineer gives a goal to Intent, Intent gives approved files to Build, Build gives commits to Eval, and Eval sends fails back to Build, breaks the code in a scratch copy to show each check can fail, and reports to the software engineer. Every skill and agent that writes prose reads writing-style.md, tropes.md, and unlisted-patterns.md.
    eng(["Software engineer<br/>gives the goal, answers the interview"])
    subgraph intentStage["Intent"]
        intent["intent<br/>skill, Fable"]
        scout["scout<br/>agent, Haiku"]
        goal[("intent.md, eval.md<br/>what done means, and a check for each line")]
        approve(["Software engineer<br/>approves both files"])
    end
    subgraph buildStage["Build"]
        build["builder<br/>agent, Opus 5.5, started by the build skill"]
        plan[("build.md<br/>the plan and its assumptions")]
        pr(["Draft PR on GitHub"])
    end
    subgraph evalStage["Eval"]
        evalS["eval<br/>skill, Opus"]
        reporter["reporter<br/>agent, Sonnet"]
        triage["triage<br/>agent, Opus"]
        breakit["break the code in a scratch copy,<br/>once for each line of done"]
        referee["referee<br/>agent, Fable"]
        reviewer["reviewer<br/>agent, Fable"]
        evidence[("evidence.nt<br/>each run and each fail's cause")]
    end
    engEnd(["Software engineer<br/>accepts fails, approves comments, marks the PR ready"])
    learn[("learnings.md")]
    subgraph writing["Writing rules"]
        voice[("writing-style.md<br/>how it reads")]
        tropes[("tropes.md<br/>AI wording to leave out")]
        catalog[("unlisted-patterns.md<br/>my own list of it")]
    end
    update["project-update<br/>skill, Sonnet"]
    gardener["gardener<br/>agent, Sonnet"]
    eng -- "goal, ticket, answers" --> intent
    intent -- "a question and paths" --> scout
    intent --> goal --> approve
    approve -- "approved" --> build
    build -.-> plan
    build -- "commits" --> pr
    build -- "report" --> evalS
    evalS -- "a fail the build caused, at most 3 trips" --> build
    evalS -. "appends" .-> evidence
    evalS -- "1. post the results" --> reporter
    reporter -- "results comment" --> pr
    evalS -- "2. find each fail's cause" --> triage
    evalS -- "3. show each check can fail" --> breakit
    evalS -- "4. judge the evidence" --> referee
    evalS -- "5. review the diff" --> reviewer
    evalS -- "eval report" --> engEnd
    evalS -. "saves what would happen again" .-> learn
    learn -. "read in the next Intent" .-> scout
    writing -. "read before writing" .-> intent
    writing -.-> build
    writing -.-> evalS
    writing -.-> reporter
    writing -.-> triage
    writing -.-> update
    writing -.-> gardener
    classDef user fill:#ffe8a3,stroke:#c98a00,stroke-width:2px,color:#0b0b0b
    classDef skill fill:#cde2fb,stroke:#2a78d6,stroke-width:2px,color:#0b0b0b
    classDef agent fill:#d3f0dc,stroke:#2b9a55,stroke-width:2px,color:#0b0b0b
    classDef store fill:#e6e0f8,stroke:#7a5cc7,stroke-width:2px,color:#0b0b0b
    classDef outside fill:#ffffff,stroke:#7d8996,stroke-dasharray:4 3,color:#0b0b0b
    class eng,approve,engEnd user
    class intent,evalS,update skill
    class build,scout,reporter,triage,referee,reviewer,gardener agent
    class goal,plan,evidence,learn,voice,tropes,catalog store
    class pr outside
    classDef step fill:#eceff2,stroke:#7d8996,stroke-width:2px,color:#0b0b0b
    class breakit step
```

*Key: yellow is the software engineer, blue a skill, green an agent, gray a step inside a skill, purple a file, and a dashed border an outside system. A dashed arrow is a file read or append.*

## Outer loop

Intent, Build, and Eval are the outer loop. `harness.md`, which a hook puts into every session, tells the main session to work out the stage and invoke its skill.

| | Intent | Build | Eval |
|---|---|---|---|
| Skill | `harness-mlops:intent` | `harness-mlops:build` | `harness-mlops:eval` |
| Starts when | the software engineer describes a feature, ticket, or bug | the software engineer approves `intent.md` and `eval.md`, or Eval sends a fail back | the builder agent's report comes in |
| Runs in | the main session | the builder agent, with none of the conversation | the main session, which starts an agent for each judgment |
| Reads | the repo, the ticket, earlier PRs, `learnings.md` | `intent.md`, `eval.md`, the code, and on a later trip each fail's output and cause | `eval.md`, `build.md`, the PR, the jobs' outputs |
| Writes | `intent.md`, `eval.md`, and the tickets for work bigger than one PR | `build.md`, tests, code, commits, a draft PR | `evidence.nt`, `fails.md`, the PR's comments, the eval report |
| Done is decided by | the software engineer | the builder agent, when the plan is built and pushed. Eval then tests that | the referee and reviewer agents, then the software engineer |
| Ends with | both files approved | a report to the main session | the software engineer marking the PR ready |

### Intent

1. The software engineer describes the goal, the ticket, the constraints, and what done looks like.
2. The scout agent looks up what the repo can answer:
   - the files, the call chain, and the tables the area uses
   - the nearest example of the same kind of change, and the commands to test and run it
   - earlier tickets and PRs, the open and draft PRs in the area, and the repo's lines in `learnings.md`
3. The harness interviews the software engineer about the rest, one question at a time with a recommended answer. How the work will be judged is one of the questions.
4. The scout agent maps every caller, job, and table reader the change reaches.
5. The harness writes `intent.md`, then `eval.md` with a check for each line of done and each path the scout agent mapped. Unit tests aren't enough, so each affected job runs in dev and its output is compared with a known-good run.
6. The software engineer approves both files. Work bigger than one PR is split into tickets first, and each branch has its own two files.

### Build

1. The builder agent writes `build.md`: the steps in order, the files each one changes, and the assumptions. For a bug, the builder agent first finds one command that reproduces it, then ranks the likely causes and tests them one at a time.
2. The [inner loop](#inner-loop) builds each step.
3. Commits are one logical change each. The branch is pushed early with a draft PR, stacked with `gh stack` when there's more than one. I keep the description to two or three plain sentences on what the change is meant to do, with no diagrams, because a reviewer reads a lot of PRs built overnight and a long description makes each PR harder to review.
4. The builder agent works through blockers and records its decisions in `build.md`. Questions for the software engineer are saved for the eval report.
5. The builder agent ends with a report, and the main session starts Eval.

### Eval

1. The harness updates the branch with its base, checks that each job can read its inputs, and runs every check in `eval.md`. Each run is recorded in `evidence.nt`, with a row for each metric, its baseline, and its bound, so a run that's better on one measure and worse on another shows both.
2. The reporter agent posts the results as one PR comment: right after the checks when one failed, and otherwise once the tests are shown to catch a break. It posts again before the eval report when a run was recorded since. The comment is generated from the records and edited in place, so the PR has the latest results in one spot and GitHub's edit history has the earlier results.
3. For a fail with a small numeric difference, the harness judges whether the size matters for how the output is used. One that doesn't matter stays a fail and goes in the report with its size, for the software engineer to overrule.
4. The triage agent compares each fail with main and records the cause.
5. The harness breaks the code on purpose in a scratch copy, once for each line of done, to show that each check can fail.
6. The referee agent opens the saved outputs and judges whether they prove each line. A run that a later commit made stale runs again, or the referee agent accepts why it still counts.
7. The reviewer agent checks the diff against the intent, once for each PR.
8. The harness drafts one comment to the people the change reaches, writes the eval report, and saves what would go wrong again.

## Inner loop

```mermaid
flowchart LR
    accTitle: The inner loop
    accDescr: The builder agent takes a step from build.md, writes a failing test, writes the code, runs the test, and reads the result. A fail goes back to the code. A pass is committed, and the next step starts.
    plan[("build.md<br/>the next step")]
    red["write a test<br/>that fails"]
    code["edit the code"]
    run["run the test"]
    pass{"Passes?"}
    commit["check the diff<br/>and commit"]
    report(["Report to the<br/>main session"])
    plan --> red --> code --> run --> pass
    pass -- "no: read the output" --> code
    pass -- "yes" --> commit
    commit -- "steps left" --> plan
    commit -- "none left" --> report
    classDef agent fill:#d3f0dc,stroke:#2b9a55,stroke-width:2px,color:#0b0b0b
    classDef store fill:#e6e0f8,stroke:#7a5cc7,stroke-width:2px,color:#0b0b0b
    class red,code,run,commit agent
    class plan store
```

The inner loop is the builder agent working by itself. The harness sets what the builder agent starts with and what it can't change, and leaves the plan and the code to the agent.

- Starts with the first step in `build.md`.
- Reads the two approved files, the code nearest the change, and the output of each test.
- Writes a failing test, then the code that passes it. The diff is checked against `code-tropes.md`, a list of habits that mark model-written code, before each commit.
- Decides it's done by the tests. Passing tests are only the agent's own view, so Eval runs the checks again and other agents judge them.
- Ends with a report when every step is built and pushed. A blocker only the software engineer can clear, such as an expired sign-in, goes first in the report, and the rest of the work carries on.

When an honest fix can't pass a check, the builder agent leaves the fail and reports it. Loosening the test, hardcoding the expected value, or hiding the error isn't allowed.

## Trips back to Build

| Eval finds | Goes to | Limit |
|---|---|---|
| A fail the triage agent traced to the build | Build, with the check, its output, and the cause | 3 trips for each fail, then the software engineer |
| A check that still passes when the code is broken on purpose | Build, to add a test that catches the break | none |
| A line the referee agent calls not proven, or a blocker from the reviewer agent | Build, with the finding | none |
| A fail that's already on main, or varies from run to run | the software engineer, with the cause | |
| A fail the triage agent couldn't trace | the software engineer, with what was compared and what's open | |
| A difference judged too small to matter | the eval report, still as a fail | |
| A fix that would change `intent.md` or `eval.md` | the software engineer | |

`harness-evidence trips` counts the commits a check failed on because of the build. Up to 3, it prints `build`. From the 4th it prints `stop`, and the harness asks the software engineer with `ACTION NEEDED:`, what each try changed, and the latest output. I capped the trips because a session keeps trying fixes on a fail it can't solve.

## The software engineer's steps

| Stage | The software engineer | The agent alone |
|---|---|---|
| Intent | answers each question, approves the tickets, approves `intent.md` and `eval.md` | the lookup and the writing |
| Build | clears a sign-in or another blocker only a person can | everything else |
| Eval | accepts or rejects the fails that are left, approves a job that isn't in `eval.md`, approves comments to people, ticks the sign-off boxes on the results comment, marks the PR ready, merges | the runs, the results comment, the causes, the judging, and each trip back to Build |

A hook asks before every merge, and before a PR is marked ready. The PRs in a stack are marked ready together.

## Locks

`lock_checks.py` runs before each Edit, Write, NotebookEdit, and Bash call Claude makes, in the main session and in every agent.

| File | Locked from | Denied | Unlocked by |
|---|---|---|---|
| `intent.md`, `eval.md` | `build.md` existing in the same folder | any change | the software engineer, who can edit them outside Claude |
| Existing tests | the branch's first record in `evidence.nt` | changing, skipping, or deleting a line. A new test is allowed | the software engineer, by creating `unlock-tests` in the branch's folder |
| A stack's `stack.md` | the first `build.md` on any branch it lists | any change | the software engineer, the same way |

The build can run unattended because it's judged against checks it can't change. If a check turns out to be wrong, the agent leaves it, carries on, and reports it. The hook reads a command's text, so a script that writes to a locked file gets past it. The referee and reviewer agents also flag a pass that came from a loosened, skipped, or deleted test.

## Outside the loop

| Task | Prompt |
|---|---|
| A small change, with no loop files | `quick fix: bump the retry count to 5` |
| A status update for Linear or Jira | `/harness-mlops:project-update` |
| A tidy of a repo's docs and rules | `have the gardener tidy this repo's docs` |
