---
paths:
  - "comparison/**"
---

# Comparison

The comparison is a benchmark. It shows whether harness-mlops does better than Claude Code with no plugin and than popular harnesses anyone can install, and what the difference costs. `comparison/README.md` has the method and the commands.

## A fair run

- Every harness gets the same plain prompt with no hints, the same mock `gh`, and the same mock of the GitHub MCP server, with no other MCP server. A PR opened with either one is in the same store. Every session can search the web and fetch a page, and its shell commands reach only the hosts `pip` installs from. It can write under `~/.config` in the run's home folder and search its own plugin's files. What the engineer in the case knows and the repo doesn't goes in `engineer-persona.md`.
- Each harness has a script in `comparison/harnesses/` with what it is, its pinned version, and how it starts. It installs in `comparison/.scratch/`, never in `~/.claude`.
- Each harness runs as a temporary plugin with `claude plugin eval`, in its sandbox. Never start a session with `claude -p`, which has none.
- `evals/smoke.py` checks the sandbox before each harness's runs, and `run.py` stops if it fails. Never skip it to get a run going.
- A setup session only sets the project up. `run.py` stops when one changes the repo's own files or opens a PR. Make that harness's `setup_prompt` stop sooner, and never loosen the check.
- A result with an `error` is a run that stopped early or got no answer from the mock engineer. `run.py --report` leaves it out of every number and lists it. Run the same command again with `--resume`, which keeps the runs that finished.
- Tell me every call a run had blocked, for any harness: a denied tool, an MCP tool that wasn't there, or a command that answered `command not found`. Add a mock for each one a harness needed, for every harness, and run again.
- A case can start from a ticket in its `issues/`, and can have answers for other systems in its `mocks/`, such as MLflow and CircleCI. Every harness gets the same ticket and the same mocks.
- A case's name starts with `easy-` or `hard-`.
- `comparison/fixtures/<case>/` has only what a run starts from. The answers, rubric, and hidden checks stay in `comparison/cases/<case>/`.
- Leave the case alone while runs are going, since each run is scored with the `check.py` on disk when it finishes.

## Running and reporting

- Suggest a run when a change could move a score, and ask me first, with the cost. Do `comparison/run.py harness-mlops no-plugin --runs 1` before `all`.
- While the harness, a case, or the sandbox is still changing, do 1 run for each harness, with `--runs 1`. Do 3 only for the numbers that go in a README.
- Compare harnesses over the same number of finished runs. The report prints no score for a harness with fewer than the rest, so run it again with `--resume` first.
- Copy the numbers in `comparison/README.md`, the README's Benchmark table, and the evals badge from the report's output.
- Never total the rubric lines that ask for harness-mlops's own kind of record, since the other harnesses were never asked for them.
- To watch the runs in Orca, give each harness its own chat on `comparison/.scratch/out/<harness>`.
