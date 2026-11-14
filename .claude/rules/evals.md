---
paths:
  - "evals/**"
  - "comparison/cases/**"
  - "comparison/fixtures/**"
---

# Evals

Evals measure how close the harness is to the goal: I can trust the result, because there's enough evidence around every decision that led to it. The goal comes first, the cases come from the goal, and the skills and agents are built to pass the cases.

## The goal

- What good looks like, at the top of `evals/README.md`, is the goal in full. Read it before changing a case.
- What good looks like and Vibe check, both in `evals/README.md`, are *protected from Claude*, since every behavior comes from them. They're in my words. Suggest a line and wait for my OK.
- Set it past what the harness can do today, even if it looks impossible. A goal the harness already meets can't show what to build next.
- The bar is a decision I'd accept without rerunning anything. A right answer with no evidence behind it fails.
- A case's name starts with the prefix of the line it tests. If it fits none, ask me whether the goal is missing a line.

| Prefix | Line of What good looks like |
|---|---|
| `understands-` | It understands the problem |
| `runs-` | It runs every job the change affects |
| `compares-` | It can tell a regression from an expected change |
| `proves-` | It only calls something done when the output proves it |
| `builds-` | I can leave it alone in Build |

## Reading a score

A case is useful for building when its score can still go up or down.

| Score | Meaning | Next step |
|---|---|---|
| 100% on every run | Saturated. It can catch a regression, but can't show an improvement | Keep it as a regression case, outside the score |
| 0% on every run | Often a broken case, with an unclear prompt, a wrong grader, or a missing fact | Solve it manually and run the graders on that. If they pass it, the case is only hard, so keep it |
| In between | It can show whether a change helped | Build to it |
| The same as the baseline | The plugin doesn't help here | Look for what gave the answer away, then make the case harder or drop it |

- The baseline is Claude Code without the plugin. When it passes every case for a skill or an agent, the hard ones included, suggest removing that skill or agent.

## My read

- My read of the output outranks the score. If I say it's poor and the cases pass, the cases are wrong.
- After a fix, redo the work that went wrong and have me read it. The second time I make the same complaint, turn it into a case.

## Cases

A case gives one skill or agent a realistic job with something easy to miss in it, then grades what it leaves behind. Agree on one case with me before writing more.

### The checklist

Go through this before adding a case and before each scored run. A case that fails a row is fixed first.

| Check | Passes when |
|---|---|
| Goal | It tests one line of What good looks like, and every line has a case. A line with none is listed under Failure modes in `evals/README.md` |
| Command | The prompt starts the skill with its slash command, such as `/harness-mlops:eval run the checks`. An agent has no slash command, so the prompt starts it by name, such as "use the referee agent to" |
| Fixtures | It runs one step, and `scaffold.sh` writes the files the earlier steps would have left. Only an end-to-end case, which goes in `comparison/`, runs more than one |
| Prompt | It's only the command and what a person would type after it, with no instructions on where to look, how to do it, or what a good answer has |
| Isolation | Both sides, and every harness in `comparison/`, load only the plugin being tested: none of my own skills, plugins, hooks, MCP servers, `CLAUDE.md`, or files in `~/.claude/` and `~/.config/`. The `init` line of the trace lists what loaded, and the tool calls show what was read |
| Tools | Every tool the step needs is in `allowed_tools`, a call to a company system is answered by a mock, and commands run in a sandbox. When a call the step needed was denied, fix the setup and leave the run out of the score |
| Difficulty | Every line of the goal has at least one case that fails today, even one that looks impossible, so there's progress left to measure |
| Saturation | No line stays at 100%. When every case for a line passes, with the plugin or on the baseline, write a harder one before the next change to a prompt, after a single run too |

### Picking a case

- Start from a line of the goal, or from a miss in my own use, and write the case before changing the prompt.
- Weigh it by what a miss costs. The hardest cases are for a job nobody ran, a regression read as noise, a pass the evidence doesn't show, and a write to a shared table.
- Include an ambiguous case, a request that looks like an ask and isn't, and one where the right output is to do nothing.
- The `description` has the behavior, what a miss would do, and which prompt, model, or default the result decides. If the result doesn't decide any of those, drop the case.
- When two cases catch the same mistake, keep the harder one.

### Building a case

- A case is a folder in `evals/` with `case.yaml`, `prompt.md`, `graders/`, and a `scaffold.sh` when it needs a repo. `tags` has the step: `intent`, `build`, or `eval`.
- Plant something small that changes the answer, where I'd find it at work, such as a run's log. It should take several files to work out, in a repo too big to read in one pass.
- Never hint in a fixture at the answer, or that something is planted.
- Leave `harness-mlops:` off an agent's name in a prompt, since a session with no plugin refuses the full name.
- An `/harness-mlops:eval` case has `disallowed_tools: [Agent]` in `prompt.md`, so it doesn't go on to Build and the judges.

### Graders

- Read a run's output first and say in plain words what's wrong with it. The grader comes from that.
- Each one checks one thing, with one PASS line and one FAIL line. Two people who know the work would agree on the verdict.
- Grade the result, such as a file or the last reply. Don't grade the steps, the trace, or which tools ran.
- For the referee agent's verdicts and the triage agent's causes, grade each field against labels in the fixture.
- Use `regex` when code can check it. Try an `llm` grader on a few outputs I labeled, and when it fails good output, change the rubric.
- `regex` runs in JavaScript, which has no `\A` or `\Z`. Use `^` and `$` without the `m` flag to match a whole file.

### Fixtures and mocks

- `evals/mocks/<server>/` has a server's tools, and `evals/fixtures/<server>/` has the data they answer with. Edit the fixture, since `evals/fill_mocks.py` writes the answers.
- A mock has the real tool's names, arguments, and output. It exits 1 on a command it doesn't know, and one that starts a job runs the repo's job with its `run.py`.
- In `scaffold.sh`, say what's planted in the opening comment, and call `load_mocks` last, since it reads the branch's commits.
- A recorded pass in a scaffold is a real one, unless the pass is the plant.
- `evals/claude-plugin-eval.sh` copies the mock commands to where the sandbox lets a session read them. When you add one, add its name to `--mocks` there, so the smoke test checks it.
- Before adding a mock or a case, list every tool the step could call: the CLIs and MCP tools its skill and agents name, and the ones earlier traces called. Each is mocked, or in `evals/blocked`. A tool goes in `evals/blocked` only when no step needs its answer.
- Keep what only the grader needs out of the session's reach.
- A mock or a fixture reads like the real work. Name a job, table, or branch for what it does, such as `progression` or `segment_sites`. Use real tools, libraries, and versions, such as scikit-learn 1.4.2, and never invent a product or a library.
- Leave "fake", "mock", "dummy", and "sample" out of every name and value, since the `mocks/` or `fixtures/` folder already says it. Nothing silly or profane either, such as `foo`, `Acme`, or a joke name.

## Runs

A run costs money, so ask me before any that calls a model, with the cost. That includes one case, or a grader on saved replies.

```bash
evals/claude-plugin-eval.sh --runs 3 -j 4
```

### Before a run

- `evals/claude-plugin-eval.sh --smoke` calls no model, so run it without asking, after any change to `claude-plugin-eval.sh`, a mock, or a scaffold, and after a Claude Code update. `claude-plugin-eval.sh` also runs it before every scored run and stops if it fails.
- A new way for a session to reach something real gets a check in `evals/smoke.py`. Loosen the sandbox and see the check fail.
- Always use `evals/claude-plugin-eval.sh`, which sets the judge model, `--no-publish`, `--keep-temp`, and the output folder. Never pass `--mocks off` or `--allow-real-servers`.
- Try a new `scaffold.sh` in a temp folder, a new regex on text that should pass and text that should fail, and a new `llm` grader on the last run's replies.
- Run a new case once with the plugin and once without it, and read both replies. After a model change, run the failing cases first.
- `--case <pattern>` and `--tag <tag>` each take one value. Web searches need `WebSearch` in `--allow-tools`.
- `max_turns` goes up to 200 and `timeout_seconds` up to 3600. A higher value stops the run from starting.

### After a run

- Open `aggregate-result.json` before telling me a run happened. A run that never started also leaves a log.
- Read the trace before fixing anything: `python3 evals/read_traces.py <output-dir>`. Check that the right skill or agent started.
- Tell me every blocked call in the run: each one under `denied calls`, each MCP tool that wasn't there, and each command that answered `command not found` from `evals/blocked`. Add a mock for each one the step needed, and leave that run out of the score.
- For each fail, add `--find "<planted fact>"`. If no session or agent saw the fact, fix the step that reads. If a report or a file left it out, fix the agent or step that wrote it.
- Copy the numbers, date, and cost into `evals/README.md` from the run's JSON. A check with no run reads "not run", and a failing case goes under Failure modes.
- When a grader, a mock, or the setup changes, leave the published scores as they are, with their date, version, and models.
