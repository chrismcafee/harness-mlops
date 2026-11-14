# Architecture

## Overview

```mermaid
flowchart TB
    accTitle: harness-mlops's session, skills, agents, hooks, files, and outside systems
    accDescr: The software engineer talks to one Claude Code session, which runs the intent, eval, project-update, and setup skills. The build skill starts the builder agent. The session starts the scout, reporter, triage, referee, and reviewer agents. Hooks check every tool call before it reaches the files or an outside system.
    eng(["Software engineer"])
    subgraph session["One Claude Code session"]
        direction LR
        subgraph main["Main session"]
            intent["intent"]
            evalS["eval"]
            other["project-update<br/>setup"]
        end
        subgraph agents["Agents, each with its own context"]
            scout["scout"]
            builder["builder<br/>started by the build skill"]
            judges["reporter, triage,<br/>referee, reviewer"]
            gardener["gardener<br/>on request"]
        end
    end
    hooks{{"Hooks<br/>deny, ask, allow, and log"}}
    subgraph files["Files on this computer"]
        direction LR
        state[("~/.local/state/harness-mlops<br/>intent.md, eval.md, build.md,<br/>evidence.nt, trace.nt")]
        config[("~/.config/harness-mlops<br/>commands.md, learnings.md, ...")]
        repo[("The repo's worktree")]
    end
    subgraph outside["Outside systems"]
        direction LR
        github(["GitHub"])
        platform(["Databricks, Dagster,<br/>MLflow, S3"])
        trackers(["Linear or Jira,<br/>Slack, Confluence"])
    end
    eng <--> main
    intent --> scout
    intent --> builder
    builder --> evalS
    evalS -- "a fail the build caused" --> builder
    evalS --> judges
    session --> hooks
    hooks -- "Read, Edit, Write, Bash" --> files
    hooks -- "MCP, and gh stack" --> github
    hooks -- "CLI" --> platform
    main -- "MCP" --> trackers
    classDef user fill:#ffe8a3,stroke:#c98a00,stroke-width:2px,color:#0b0b0b
    classDef skill fill:#cde2fb,stroke:#2a78d6,stroke-width:2px,color:#0b0b0b
    classDef agent fill:#d3f0dc,stroke:#2b9a55,stroke-width:2px,color:#0b0b0b
    classDef store fill:#e6e0f8,stroke:#7a5cc7,stroke-width:2px,color:#0b0b0b
    classDef outside fill:#ffffff,stroke:#7d8996,stroke-dasharray:4 3,color:#0b0b0b
    classDef hook fill:#fbd9d3,stroke:#c0492f,stroke-width:2px,color:#0b0b0b
    class eng user
    class intent,evalS,other skill
    class scout,builder,judges,gardener agent
    class state,config,repo store
    class github,platform,trackers outside
    class hooks hook
```

*Key: yellow is the software engineer, blue a skill, green an agent, purple files, red hooks, and a dashed border an outside system.*

- The main session talks to the software engineer and moves the work through Intent, Build, and Eval. `harness.md`, which a hook loads when a session starts, tells the main session to.
- Each agent does one job with the context and tools that job needs, and returns one report.
- The skills and agents pass each other files and arguments. No agent reads another's conversation.

## Design patterns

The names are from Google Cloud's [guide to agent design patterns](https://docs.cloud.google.com/architecture/choose-design-pattern-agentic-ai-system).

| Pattern | Use in harness-mlops |
|---|---|
| Loop | The outer loop. Eval sends a fail back to Build until none is left that the build caused, with at most 3 trips for one fail |
| ReAct | The inner loop. The builder agent edits, runs a test, reads the result, and repeats |
| Sequential | Intent, Build, and Eval run in order. Intent's last step invokes `build` and Build's invokes `eval`, so I don't leave the order to the model |
| Coordinator | The main session reads the request, works out the stage, and invokes its skill |
| Hierarchical task decomposition | The builder agent does Build, and can start a worker session for each branch of a stack |
| Parallel | Workers build branches that don't need each other's code side by side, each in its own worktree |
| Review and critique | The referee agent judges the evidence and the reviewer agent judges the diff, both with fresh context, because a judge that reads the author's reasoning tends to agree with it |
| Human in the loop | The software engineer approves the intent and the eval, decides the fails that are left, and marks the PR ready |

The scout, reporter, triage, referee, and reviewer agents are *agents as tools*: the main session gives an agent some paths, reads the agent's report, and decides the next step.

## Shared files

| From | To | Passed |
|---|---|---|
| Software engineer | main session | the goal, the ticket, answers to the interview, and approvals, in the conversation |
| Main session | scout agent | a question and the paths to read, in the prompt. The scout agent returns a report |
| Intent | builder agent | the worktree path, the branch, the base branch, and the branch's folder, in the `build` skill's args. The builder agent reads `intent.md`, `eval.md`, and `harness.md` from disk |
| Eval | builder agent, on a later trip | the same args plus the PR number and each fail's check, output file, and cause or finding |
| Builder agent | main session | a report, plus `build.md`, the commits, and the draft PR |
| Eval | reporter agent, triage agent, referee agent, reviewer agent | the worktree path, the branch, and the branch's folder, plus the base branch for all but the reporter agent and the PR number for all but the reviewer agent. None of them is given `build.md`, and the referee agent is given no opinion on the results |
| A branch in a stack | the other branches | `stack.md`, which Intent writes, and `notes.md`, which the builder agent and Eval add to. Both are in the outputs folder that all worktrees share |
| Triage agent | Eval | `fails.md`, and a `Cause` record for each fail in `evidence.nt` |

## Grading

Deterministic code, an LLM, and the software engineer, as the human in the loop, each grade a check.

| Grader | Grades | Limit |
|---|---|---|
| Deterministic code | Each check in `eval.md` is a command: a test, a dev job, or a script or query that compares a job's output with a known-good run. `harness-evidence` refuses a pass when a metric is outside the bound recorded with it, refuses a CI pass until every check on the PR has finished with no fail, and works out whether a later commit made a run stale | The agent writes the comparison for the job in front of it and records the result it read, so the script is saved for the referee agent |
| LLM | The referee agent, which didn't write the code, opens each run's output and the script that produced it, and judges whether they prove the line of done. The triage agent traces each fail, and the reviewer agent reads the diff | A judge can be wrong, so each verdict names the file and line or the run it's based on |
| Software engineer, the human in the loop | I approve `intent.md` and `eval.md`, decide the fails the build didn't cause, tick each result's sign-off box on the PR after opening its run, and mark the PR ready | I read the graded evidence, and the code only where it points me |

Tests run locally in both stages. In Build, the builder agent writes a failing test, watches it fail, and writes the code that passes it. In Eval, the main session runs each check in `eval.md` in the worktree, then breaks the code in a scratch copy, once for each line of done, and runs the check again to see it fail.

CI results come from the PR. A session reads the PR's check runs and commit statuses with the GitHub MCP tool `pull_request_read`, and `github.py` saves each reply in `github/`. `harness-evidence record --ci-pr` reads those saved replies, so a CI result is never typed in from memory. It refuses a read that's over 10 minutes old, a partial list, and a PR with a newer commit than the checks.

## Guardrails

```mermaid
flowchart LR
    accTitle: The hooks' answer to each kind of call
    accDescr: A force push, a change to a locked check or test, a full read of a long file, and an agent's call outside its job are denied. Deleting shared data, merging, and marking a PR ready ask the software engineer. Reads and writes in the plugin's two folders are allowed.
    push["Force push"] --> deny{{"Denied"}}
    lock["Change to intent.md or eval.md<br/>once build.md exists"] --> deny
    test["Change to an existing test<br/>once there's evidence"] --> deny
    read["Full read of a file<br/>over 350 lines"] --> deny
    job["Agent's call<br/>outside its job"] --> deny
    data["Command that drops, replaces,<br/>or deletes shared data"] --> ask{{"Asks the software engineer"}}
    merge["Merge, or marking<br/>a PR ready"] --> ask
    own["Other read or write in the<br/>plugin's two folders"] --> allow{{"Goes through"}}
    classDef no fill:#fbd9d3,stroke:#c0492f,stroke-width:2px,color:#0b0b0b
    classDef maybe fill:#ffe8a3,stroke:#c98a00,stroke-width:2px,color:#0b0b0b
    classDef yes fill:#d3f0dc,stroke:#2b9a55,stroke-width:2px,color:#0b0b0b
    class deny no
    class ask maybe
    class allow yes
```

The hooks in `hooks/hooks.json` run in the main session and in every agent:

- `session_start.py` (SessionStart) puts `harness.md` into the context on startup, clear, and compact, with the repo's outputs folder filled in.
- `large_read.py` (PreToolUse on Read, Grep, Glob, and Bash) denies a full read of a file over 350 lines, with Read or `cat`, in the main session and the builder agent. The loop's files and the plugin's own files are exempt. The hook approves any other Read, Grep, or Glob in the repo's outputs folder or `~/.config/harness-mlops/`.
- `lock_checks.py` (PreToolUse on Edit, Write, NotebookEdit, and Bash) denies a change to a locked file. A stack's `notes.md` takes new lines only through `harness-evidence note`. The hook approves any other Edit or Write in the plugin's two folders.
- `shared_data.py` (PreToolUse on Bash) asks before a command that drops, replaces, or deletes shared data, and before `gh stack merge`, `gh stack submit --open`, `gh pr merge`, and `gh pr ready`. A force push is denied. In a repo whose git config sets `harness-mlops.askForceWithLease`, the hook asks before `--force-with-lease` instead. I set that config in my plugin repos, which I keep squashed, and never in a repo the loop runs in.
- `github.py` (PreToolUse and PostToolUse on every MCP tool) asks before a merge or marking a PR ready through the GitHub MCP, and an agent can only open drafts. The reporter agent can post only the text `harness-evidence` wrote, and only on a PR the software engineer opened. The hook swaps that text into the call, so no model retypes it, and saves what was read from GitHub for `harness-evidence`, which is a script and can't call an MCP tool.
- `agent_tools.py` (PreToolUse on Bash, Edit, Write, and NotebookEdit) limits each agent to its job, keyed on `agent_type`. A `tools:` line can't limit Bash, and a plugin agent ignores `hooks` in its own frontmatter, so I put the limits here.
- `trace.py` (PostToolUse, PostToolUseFailure, PermissionDenied, Stop, SubagentStop) appends to `trace.nt` in the repo's outputs folder.

A merge waits on this prompt every time, even when the tool is on the software engineer's allow list:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/merge-dark.png">
  <img src="assets/merge-light.png" width="720" alt="Claude Code's permission prompt for merging PR 42. The hook's message says the user starts a merge, and to approve it only if you asked for it. The choices are yes and no.">
</picture>

For `databricks bundle run <key>`, `shared_data.py` finds the job in the bundle's YAML and scans its definition and the local notebooks, Python, and SQL files it names. The hook asks if any of them drops, replaces, or deletes data, or if it can't find the job and the target isn't in development mode.

The hooks read a command's text. A script, a module a job imports, a wheel, or an `aws s3 cp` over an existing object gets past them, so `harness.md` tells Claude to read those before running them.

Tools follow least privilege. An agent's only MCP tools are the GitHub ones its job needs, plus context7 for the builder agent. The main session has the rest of the software engineer's MCP servers, so the scout agent reports what it reads in the repo and the main session searches the tracker, Slack, and the wiki.

For the harness itself, [evals/](../evals/README.md) grades each stage's output with the plugin and without it, [comparison/](../comparison/README.md) scores it against other harnesses, and `tests/` covers each hook's decision on a call, which has one right answer.

## Skills

| Skill | Runs in | Model | Job |
|---|---|---|---|
| `intent` | main session | fable | Scouts, interviews one question at a time, writes `intent.md` and `eval.md`, gets approval, invokes `build` |
| `build` | main session | sonnet | Starts the builder agent, which writes `build.md`, builds test-first, commits, pushes, opens a draft PR, and ends with a report. Then invokes `eval` |
| `eval` | main session | opus | Runs the checks, records evidence, starts the reporter, triage, referee, and reviewer agents, writes the eval report and the retro |
| `project-update` | main session | sonnet | Drafts a status update for Linear or Jira |
| `setup` | main session | sonnet | Writes the software engineer's config in `~/.config/harness-mlops/` |

I run Intent on Fable, the most capable model, because it's where a mistake costs the most. Build works from `intent.md` and `eval.md` and Eval proves them, so a missed constraint there turns into wasted builds and dev jobs. Eval is on Opus, which is strong at long debugging work and cheaper than Fable for the many turns Eval takes. The `build` skill only starts the builder agent, so it's on Sonnet. Project updates and setup are on Sonnet too, since they read status or ask setup questions and write short text.

Claude matches what the software engineer types to each skill's `description` by meaning, with no keyword list, and `harness.md` tells it to do that before anything else. A slash command always runs its skill.

A stage's `SKILL.md` or agent file stays short and points to `references/` for detail. `skills/build/references/` also has the writing rules, `writing-style.md`, `tropes.md`, and `unlisted-patterns.md`, that every skill and agent that writes prose reads. The format of what the harness writes is in [`templates/`](../templates/README.md): the PR description and comments, the files in the branch's folder, the files a stack shares, the evidence and trace, the reports, and the tickets. The skills and agents point to it, and `harness-evidence` fills in the PR comments from it. `skills/eval/scripts/evidence.py` is on the path as `bin/harness-evidence`.

## Agents

An agent has only the tools on the `tools:` line of its file in `agents/`. The `mcp__github__` tools are the GitHub MCP server's, and ToolSearch loads them.

| Agent | Model | Tools | Limits | Writes | Doesn't see |
|---|---|---|---|---|---|
| builder | opus 5.5 | Read, Grep, Glob, Bash, Edit, Write, NotebookEdit, Agent, WebFetch, WebSearch, ToolSearch, mcp__github__create_pull_request, mcp__github__update_pull_request, mcp__github__pull_request_read, mcp__context7__resolve-library-id, mcp__context7__query-docs | No full read of a file over 350 lines. Opens PRs only as drafts | code, tests, `build.md`, commits, PR | the conversation |
| scout | haiku | Read, Grep, Glob, Bash, ToolSearch, mcp__github__pull_request_read, mcp__github__list_pull_requests | Bash can't commit, push, change the worktree, write to GitHub, Databricks, or S3, or write a file outside a temp folder | a report | the conversation |
| reporter | sonnet | Read, Grep, Glob, Bash, ToolSearch, mcp__github__get_me, mcp__github__pull_request_read, mcp__github__add_issue_comment, mcp__github__update_issue_comment, mcp__github__update_pull_request | As the scout agent. `harness-evidence` runs only `comment`, `folder`, `render`, `stale`, and `testing`. Posts only the files `harness-evidence` wrote, on the software engineer's own PRs | the PR's results comment and Testing section | the conversation |
| triage | opus | Read, Grep, Glob, Bash, Write, ToolSearch, mcp__github__get_me, mcp__github__pull_request_read | As the scout agent. `harness-evidence` runs only `cause`, `fails --dry-run`, `folder`, `stale`, `render`, and `trips`. Write goes only to `fails.md` in the branch's folder | `fails.md`, a cause for each fail in `evidence.nt` | the conversation, `build.md` |
| referee | fable | Read, Grep, Glob, Bash, ToolSearch, mcp__github__pull_request_read | As the scout agent. `harness-evidence` runs only `folder`, `stale`, `render`, and `trips` | a report | the conversation, `build.md`, a stack's `notes.md`, any opinion on the results |
| reviewer | fable | Read, Grep, Glob, Bash, ToolSearch, mcp__github__pull_request_read | Bash runs only read-only git, `gh stack` commands that read a stack, and commands that read files | a report | the conversation, `build.md`, a stack's `notes.md` |
| gardener | sonnet | Read, Grep, Glob, Bash, Edit, Write, ToolSearch, mcp__github__create_pull_request | Can't mark a PR ready, merge, review, or push to the default branch | doc and rule fixes in a repo | the conversation |

- The scout agent is on Haiku, the smallest and cheapest model, because it reads many files, writes a short report, and makes no judgment calls.
- The reporter and gardener agents are on Sonnet because they write up recorded facts, or fix docs that no longer match the code.
- The builder and triage agents are on Opus because writing code and tracing a fail to its cause take careful reasoning over code.
- The builder agent is pinned to Opus 5.5 until a newer Opus does this work. Opus 5.6 declines work on pretraining data, tokenizers, architectures, optimizers, and scaling, or passes it to 5.5, and building and training models is what this harness is for. The triage agent and the `eval` skill read that code and don't write it, so they stay on the latest Opus.
- The referee and reviewer agents are on Fable. The referee agent decides whether the work is done, and nothing after it catches a false pass. The reviewer agent runs once for each PR, so the larger model costs little there. Neither shares the builder agent's model, so they don't share its blind spots.

## Tools

| Tool | Used by | Purpose |
|---|---|---|
| Linear MCP server | main session in Intent and `project-update` | reading the ticket and earlier tickets, publishing a spec and its tickets with blocked-by links, and drafting status updates, when `issue-tracker.md` names Linear |
| Atlassian MCP server | main session in Intent and `project-update` | the same for Jira when `issue-tracker.md` names it, and searching Confluence for whether code a change would remove is still used |
| Slack MCP server | main session in Intent | searching for whether code a change would remove is still used. A message or page is drafted, and sent only after the software engineer's OK |
| context7 MCP server | builder agent | current library docs, before an upgrade or a call to an API the repo doesn't already use. Without context7, the builder agent searches the web |
| `git` | builder agent, gardener agent, Eval, triage agent, referee agent, reviewer agent, `harness-evidence` | the builder agent commits, pushes, and bisects bugs. The gardener agent commits doc fixes on its own branch. Eval reads `git log` for the heads-up. The triage agent exports main with `git archive` to compare against. The referee and reviewer agents read `git diff` and `git show`. `harness-evidence` reads commit history and diffs to find stale evidence |
| GitHub MCP server | main session, and every agent for its own job | the builder agent opens draft PRs. The reporter agent posts the results comment that `harness-evidence` wrote. The triage, referee, reviewer, and scout agents read PRs, comments, and CI. Eval lists open PRs and past commits for the heads-up, and posts comments after the software engineer's OK |
| `gh stack` | builder agent, Eval | the builder agent sets up, links, and pushes stacks, and Eval syncs the stack with its base. The GitHub MCP server has no tools for stacks, and `gh` is used for nothing else |
| `databricks` CLI | Eval, triage agent, setup | Eval validates, deploys, and runs the affected bundle jobs in dev and reads their runs. The triage agent reads the parameters of earlier runs. Setup lists the CLI profiles |
| Dagster | Eval | running the affected Dagster jobs in dev with the commands in `commands.md` |
| MLflow | Eval, triage agent, referee agent | the run behind each Databricks or Dagster job, for its metrics, params, and installed packages |
| `aws` CLI | Eval, triage agent, setup | signing in with an SSO device code, and reading job inputs, outputs, and released artifacts in S3 with a read-only profile. Setup lists the profiles |
| `kubectl` | setup | listing contexts for `infra.md` |
| `orca` CLI | builder agent | a worktree and a worker session for each branch of a stack built in parallel |
| `uv`, `pytest`, `ruff` | builder agent, Eval | the repo's tests and lint, as `commands.md` lists them |
| `harness-evidence` | builder agent, Eval, reporter agent, triage agent, referee agent | recording runs and causes, counting trips, rendering the results, and showing a stack's branches and notes |

## Memory

| Kind | Place |
|---|---|
| Short-term | The main session's conversation, gone after `/clear`, a compaction, or the end of the session. An agent starts empty on each call |
| Working | The branch's folder: the intent, the checks, the plan, and what's proven so far |
| Episodic | `evidence.nt` and `trace.nt`: each check that ran, and each tool call |
| User profile | `persona.md`, `issue-tracker.md`, `infra.md`, and `storage.md`: the software engineer's role, comms rules, tracker, profiles, and which data is shared |
| Semantic | `commands.md`, `baselines.md`, and `learnings.md`: commands that work, known-good runs, and facts about each repo |
| Procedural | The skills, with `writing-style.md`, `tropes.md`, and `unlisted-patterns.md`. A plugin update changes them |

- A stage writes what a later stage needs to the branch's folder first, so no stage depends on the conversation. A new session on the branch picks up where the last one stopped.
- A few files read at known steps are enough for one software engineer, so there's no vector store or search over past sessions.

### Continuous improvement

A learning is one line in `~/.config/harness-mlops/learnings.md`, and the next piece of work starts by reading it.

```mermaid
flowchart LR
    accTitle: How harness-mlops saves and reuses learnings
    accDescr: The scout agent reads learnings.md at Intent, the work goes through Build and Eval, and the retro at the end of Eval writes and prunes learnings.md. My feedback on the harness is written there too. A learning that's specific to some work moves to the software engineer's config, and a general one changes the harness.
    scout["scout agent<br/>reads the repo's lines at Intent"]
    work["Build and Eval"]
    retro["retro, at the end of Eval<br/>writes and prunes"]
    learn[("learnings.md")]
    me(["My feedback<br/>on the harness"])
    config[("The software engineer's config, not tracked<br/>commands.md, infra.md, baselines.md")]
    plugin[("The harness<br/>skills, agents, hooks, eval cases")]
    learn --> scout --> work --> retro --> learn
    me --> learn
    learn -- "specific to some work" --> config
    learn -- "general" --> plugin
    classDef user fill:#ffe8a3,stroke:#c98a00,stroke-width:2px,color:#0b0b0b
    classDef skill fill:#cde2fb,stroke:#2a78d6,stroke-width:2px,color:#0b0b0b
    classDef agent fill:#d3f0dc,stroke:#2b9a55,stroke-width:2px,color:#0b0b0b
    classDef store fill:#e6e0f8,stroke:#7a5cc7,stroke-width:2px,color:#0b0b0b
    class me user
    class work,retro skill
    class scout agent
    class learn,config,plugin store
```

*Key: yellow is me, blue a skill, green an agent, and purple files.*

- The retro looks at what sent work back to Build or needed the software engineer, and saves what would happen again. A command goes in `commands.md` and a fact about the repo in `learnings.md`. A problem with the harness itself goes there too, under its own heading. A mistake a test could catch goes in the eval report as a follow-up.
- The retro runs once for each branch, so one turn's detour doesn't become a rule. It also deletes a line that's no longer true, or that a test or a rule now covers.
- When I work on improvements, I go through the file and move each line out, to the config file that fits or into the harness.
- The learnings that apply to a change go in its `intent.md`, so Build and Eval work from them too.

## Saved files

```text
~/.local/state/harness-mlops/outputs/<repo>-<hash>/
├── trace.nt
├── github/
├── stacks/<bottom branch>/
│   ├── stack.md
│   └── notes.md
└── <branch>/
    ├── intent.md
    ├── eval.md
    ├── build.md
    ├── evidence.nt
    ├── fails.md
    ├── referee-report.md
    ├── results-comment.md
    └── out/
```

| File | Contents | Written by | Read by |
|---|---|---|---|
| `intent.md` | what has to be true | Intent | every stage, and the builder, reporter, referee, and reviewer agents |
| `eval.md` | the checks | Intent, from `intent.md` | builder agent, Eval, reporter agent, referee agent |
| `build.md` | the plan, its assumptions, and each decision made without asking | builder agent | builder agent, main session, retro. The triage, referee, and reviewer agents skip it |
| `evidence.nt` | every run, its result, and each fail's cause. Records are only added | `harness-evidence` | reporter agent, triage agent, referee agent, retro |
| `out/` | a copy of each output a run or a cause names, and of each script written for a check | `harness-evidence` | triage agent, referee agent |
| `fails.md` | where each fail comes from | triage agent | Eval, software engineer |
| `referee-report.md` | the referee agent's last report | Eval | the referee agent on a later run, which judges only the lines whose run changed |
| `results-comment.md`, `fails-comment.md`, `description.md` | the text for the PR | `harness-evidence` | `github.py`, which swaps the text into the GitHub call |
| `stack.md` | a stack's branches in order, and the decisions they share | Intent | every branch in the stack |
| `notes.md` | what one branch changed that affects another | builder agent and Eval, with `harness-evidence note` | builder agent and Eval on the other branches. The referee and reviewer agents skip it |
| `github/` | the PRs, comments, and CI checks last read | `github.py` | `harness-evidence` |
| `trace.nt` | every tool call, the tokens used, and each deny or ask | `trace.py` | the trace report, retro |

- `<repo>-<hash>` is the main checkout's folder name and 8 characters of a hash of its git folder's path. Every worktree of a repo shares one folder, and two clones never do.
- The software engineer's files are in `~/.config/harness-mlops/`.
- Results of the plugin's own evals go in `~/.local/state/harness-mlops/evals/<date>/`. The benchmark's go in `comparison/.scratch/`, which git ignores.
- Both folders outlast sessions, restarts, updates, and an uninstall, and only the software engineer deletes them. A branch's folder can go once its PR merges.
- The files aren't in `${CLAUDE_PLUGIN_DATA}`, since Claude Code protects `~/.claude` and a write there prompts or is denied. A restart empties `/tmp`, and the locks depend on `build.md` and `evidence.nt` existing.

## Influences

I tried most of the published harnesses and skill sets before I wrote this one. I found that a harness should be modeled on its owner's own workflow. In mine, I build up the context before any code is written, spend most of my time on testing, and explain a body of work to my team in a few plain sentences. The out-of-the-box skills are a good way to give structure to app development that has none.

| Inspiration | Notes |
|---|---|
| [Superpowers](https://github.com/obra/superpowers) | An outer loop that moves from one skill to the next, and loading `harness.md` with a SessionStart hook |
| Matt Pocock's [skills](https://github.com/mattpocock/skills) | The interview from `/grill-me`, specs and tickets for work bigger than one PR, test-first builds, and bug diagnosis |
| [HumanLayer](https://github.com/humanlayer/humanlayer)'s `/rpi` | Starting each stage in a new context from the files the last one wrote |
| Kun Chen's [`no-mistakes`](https://github.com/kunchenguid/no-mistakes) | Reviewing the diff against the intent is a good idea, but a gate on each push is the wrong place for me. I prefer it downstream, once per PR in Eval |
| Spotify's shunt | Denying a full read of a long file and sending the question to a cheaper model is a good idea. A short hook and a 20-line agent file do it, so there's no need to install the whole thing |
| Sprinto's evidence engine | I'd already been using the word "evidence" for a check's record. They came up with it first, so this is the credit |
| OpenAI's [harness engineering post](https://openai.com/index/harness-engineering/) | The gardener agent's name, from its doc-gardening agent |
