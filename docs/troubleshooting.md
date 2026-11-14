# Troubleshooting

`harness-evidence` is a shell command that Claude runs to record a branch's check runs and read them back. `harness-evidence folder` prints the branch's folder.

## A check stuck on fail

- `harness-evidence trips` prints which trip back to Build each fail is on. After `stop`, the harness waits for the software engineer.
- Open the run's saved output in the branch's `out/` folder, and the cause in `fails.md`.
- A fail judged too small to matter, or accepted by the software engineer, is still recorded as `fail`. Its `privateNote` in `evidence.nt` has the reason.

## A pass that no longer counts

`harness-evidence stale` prints whether each run still counts at the latest commit. A run goes stale when a later commit changes a path it loaded. Rerun the check, or record why the run still counts with `harness-evidence carry`, which the referee agent judges.

## A denied edit

- `intent.md` and `eval.md` lock when `build.md` exists, and existing tests lock at the first recorded result. To unlock one, see [Locks](workflow.md#locks).
- A full read of a file over 350 lines is denied in the main session and the builder agent. Read part of it, or ask the scout agent.
- The reason for each deny or ask is in `trace.nt`, and the trace report under Tool calls lists them.

## No results comment on the PR

- `claude mcp list` shows whether the GitHub MCP server is connected under the name `github`.
- The reporter agent posts only on a PR the software engineer opened, and only the text `harness-evidence` wrote. That text is in `results-comment.md` in the branch's folder.
- A PR with more than 100 comments has to be read page by page first, and the script says which page is missing.

## A branch behind its stack

`harness-evidence stack` prints each branch with its commit, its results, whether it needs a sync, and the notes the branches left each other.

## A session that skips the loop

`harness.md` loads when a session starts, so a session that was open before an install or an update needs a restart. A resolver in `~/.claude/RESOLVER.md` can also send the work elsewhere, as [Setup](setup.md#resolver-rows) shows.

## Check states

```mermaid
stateDiagram-v2
    accTitle: A check's result in evidence.nt
    accDescr: A long job is recorded as running, then as pass or fail. The triage agent records a fail's cause. A fail the build caused goes back to Build, and the others are judged too small to matter or accepted by the software engineer.
    [*] --> running: a long job starts
    [*] --> pass
    [*] --> fail
    running --> pass
    running --> fail
    pass --> stale: a later commit changes what it loaded
    stale --> pass: rerun, or carried with a reason
    fail --> traced: the triage agent records the cause
    traced --> pass: Build fixes it, and it runs again
    traced --> accepted: the software engineer accepts it
    traced --> judged: too small to matter
    accepted --> reopened: a rerun or a reviewer contradicts it
```

`evidence.nt` and `trace.nt` are N-Triples under `urn:ev:` with PROV-O terms. Every field is listed in [templates/observability/](../templates/observability/). The main fields on a run are:

| Field | Contents |
|---|---|
| `proves` | the line of done, word for word |
| `result`, `command`, `branch` | the outcome, and what ran on which branch |
| `covers` | the paths the job loads. A later commit outside them leaves the run valid |
| `prov:used`, `prov:generated` | the commit and the tables it read, and the tables it wrote |
| `metric` | a value against its baseline and bound |
| `url` | links such as an MLflow run |
| `output`, `script` | the saved copy in `out/` of what a run printed, and of a script written for the check |
| `privateNote` | a "judged:" or "accepted:" decision and its reason, which is never published |

`harness-evidence` only adds records. A rerun adds a run, and the latest one counts. A correction is a new record that points back at a run: a `Cause`, `Carry`, `Reword`, `Retire`, or `Withdraw`. `harness-evidence render` prints the results comment built from `evidence.nt`.

## Tool calls

`python3 skills/eval/scripts/trace_report.py` sums up `trace.nt` for the repo it runs in: tool calls and tokens by agent, the calls that failed, the calls a hook denied or asked about, and the files read whole most often. `--branch <branch>` keeps one branch, and `--json` prints JSON. The eval report has the same summary.

- A call has the session, the branch, the agent and its model, the tool, what it targeted, and the time. Calls made before the branch was checked out, such as the start of Intent, are logged under the branch that was checked out.
- A call refused at a permission prompt fires no hook, so it isn't logged.

## Transcripts

The interview, the agents' reports, and the eval report are only in the session's transcript, `~/.claude/projects/<folder>/<session id>.jsonl`. The session's id is on every call in `trace.nt` as `ev:session`, and an agent's transcript is in a `subagents/` folder next to it. Claude Code deletes transcripts after `cleanupPeriodDays`.
