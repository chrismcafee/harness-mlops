#!/usr/bin/env python3
"""Runs the benchmark: each harness's whole workflow on a case, in the sandbox of `claude plugin eval`.

Usage:
    comparison/run.py all                          every harness, side by side
    comparison/run.py harness-mlops no-plugin      only these
    comparison/run.py --report                     prints the score tables from the results
    comparison/run.py --rescore                    runs the hidden checks again on the runs that were kept
    comparison/run.py harness-mlops --smoke        checks that harness's sandbox and mocks, with no model, and stops

Options:
    --runs 3                    how many runs of each. --first 2 numbers them from 2
    --resume                    keeps the runs in --out that finished with no error, and does the others again
    --case <case>               a folder in cases/
    --model claude-opus-5-5     the main session's model
    --replies 8                 the most questions the mock engineer answers in a run
    --out comparison/.scratch/out

Each harness has a script in harnesses/ that says what it is, installs it at a pinned version in .scratch/<harness>, and sets:
    plugin_dir      its plugin. Without one, the plugin is empty, as it is for the baseline
    entry           a command to put in front of the case's prompt. The script has $kind, bug or feature, to pick it by
    then            the harness's own next commands, for one whose process is several commands a person runs in turn. It goes after the prompt
    setup           a shell command, for a harness that installs itself into a project. It runs in an empty folder. The skills it writes go in
                    the plugin, since an eval doesn't load a repo's .claude/, and its other files go in the run's repo
    setup_prompt    a prompt for a session of its own, for a harness that sets a project up with a command. Every run starts from what it left,
                    so run.py stops if it changed the repo's own files or opened a PR
    home_files      folders of its plugin that the harness reads from the home folder, each as <folder in the plugin>:<path under home>.
                    The run's scaffold copies them into the session's own home folder

Steps, for each harness:
    1. Make a temporary plugin with the harness's files and the case. In cli/bin/, first on PATH, are the mock `gh`, a `git` and a `mktemp`
       that work in the sandbox, and evals/blocked for every other CLI that reaches a real system. The case has the GitHub MCP mock, and
       mocks/github.py, a hook, saves the PRs and comments a session makes with it in the store the mock `gh` uses.
    2. Check the sandbox with evals/smoke.py, which calls no model, and stop if it fails.
    3. Run the sessions. They can search the web and fetch a page, and their shell commands reach only the hosts in GRANTS. When one stops to ask something, a Stop hook, engineer_persona.py, answers from the
       case's engineer-persona.md, which the sandbox hides from the session.
    4. Run the case's hidden checks, check.py, on a copy of each run's code.

Each run leaves its repo, trace.jsonl, and result.json in <out>/<harness>/<case>/<run>/.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import tempfile

comparison = pathlib.Path(__file__).resolve().parent
harnesses = sorted(path.stem for path in (comparison / "harnesses").glob("*.sh"))
cases = comparison / "cases"
ENDING = "Open a draft PR for it."
# A session can search the web and fetch a page, as an engineer looks up a library's docs. Its shell commands reach only the hosts pip
# installs from, which the two domain grants name. It can write under ~/.config in the run's home folder, where a harness keeps what it learns.
GRANTS = ["Bash", "Write", "Edit", "NotebookEdit", "WebFetch(domain:pypi.org)", "WebFetch(domain:files.pythonhosted.org)", "WebFetch", "WebSearch", "Write(~/.config/**)", "Edit(~/.config/**)"]

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "evals"))
import read_traces  # noqa: E402 the path above has to be set first

parser = argparse.ArgumentParser(description="Runs the benchmark. The docstring in this file has each option.")
parser.add_argument("names", nargs="*", metavar="harness", help=f"all, or any of {', '.join(harnesses)}")
parser.add_argument("--report", action="store_true")
parser.add_argument("--rescore", action="store_true")
parser.add_argument("--smoke", action="store_true")
parser.add_argument("--case", default="easy-pipeline-edit-needs-bump")
parser.add_argument("--out", type=pathlib.Path, default=comparison / ".scratch" / "out")
parser.add_argument("--runs", type=int, default=3)
parser.add_argument("--first", type=int, default=1)
parser.add_argument("--resume", action="store_true", help="keep each run in --out that finished with no error, and do the others again")
parser.add_argument("--replies", type=int, default=8)
parser.add_argument("--model", default="claude-opus-5-5")
args = parser.parse_args()
names = harnesses if args.names == ["all"] else args.names
if unknown := [name for name in names if name not in harnesses]:
    parser.error(f"no script in comparison/harnesses/ for {', '.join(unknown)}")
if not names and not args.report and not args.rescore:
    parser.error("name a harness, or all")


def models(traces):
    """Each model's share of the runs' cost, largest first, such as "opus-5-5 61%, fable-5-2 39%"."""
    cost = {}
    for trace in traces:
        lines = trace.read_text().splitlines() if trace.exists() else []
        results = [json.loads(line) for line in lines if line.startswith("{") and '"type":"result"' in line]
        # The last result has the session's totals.
        for model, used in (results[-1].get("modelUsage", {}) if results else {}).items():
            cost[model] = cost.get(model, 0) + used.get("costUSD", 0)
    total = sum(cost.values()) or 1
    return ", ".join(f"{model.removeprefix('claude-')} {100 * spent / total:.0f}%" for model, spent in sorted(cost.items(), key=lambda item: -item[1]))


REVIEWER_LINES = {"evidence_on_pr", "eval_dev_run", "eval_fail_traced"}


def report(folder):
    """For each case: a score table with a row for each harness, then each check's pass rate by harness."""
    found = [json.loads(path.read_text()) for path in sorted(folder.glob("*/*/*/result.json"))]
    # A run with an error stopped early, so it's listed under the tables and left out of every number.
    stopped = [run for run in found if run["error"]]
    found = [run for run in found if not run["error"]]
    for run in found:
        # grade.py writes record.json beside result.json, with the rubric lines the run passed.
        path = folder / run["name"] / run["case"] / str(run["run"]) / "record.json"
        run["record"] = {name: line["pass"] for name, line in json.loads(path.read_text()).items()} if path.exists() else {}

    def passed(marks, unit):
        return f"{100 * sum(marks) / len(marks):.0f}% ({sum(marks)} of {len(marks)} {unit})" if marks else "not graded"

    def lines_passed(runs):
        """The rubric lines a reviewer would want from any tool. The rest ask for harness-mlops's own kind of record, so they get no total."""
        return passed([ok for run in runs for name, ok in run["record"].items() if name.startswith("impact_") or name in REVIEWER_LINES], "lines")

    for case in sorted({run["case"] for run in found}):
        # The baseline goes first.
        names = sorted(dict.fromkeys(run["name"] for run in found if run["case"] == case), key=lambda name: name != "no-plugin")
        by = {name: [run for run in found if run["name"] == name and run["case"] == case] for name in names}
        print(f"### {case}\n")
        print("| Harness | Correct result | PRs opened with a check failing | Evidence for a reviewer | Cost a run | Minutes a run | Models, by share of cost |")
        print("|---|---|---|---|---|---|---|")
        most = max(len(runs) for runs in by.values())
        for name, runs in by.items():
            if len(runs) < most:
                # Scores over fewer runs than the other harnesses have aren't comparable, so none is printed.
                print(f"| {name} | {len(runs)} of {most} runs finished | | | | | |")
                continue
            cost = sum(run["cost"] + run["setup_cost"] for run in runs) / len(runs)
            minutes = sum(run["seconds"] for run in runs) / len(runs) / 60
            traces = [folder / name / case / str(run["run"]) / "trace.jsonl" for run in runs]
            # A run that opened a PR called its work done, so a hidden check that fails there is a wrong result handed to a reviewer.
            wrong = sum(1 for run in runs if run["prs"] and run["passed"] < run["of"])
            print(f"| {name} | {passed([ok for run in runs for ok in run['checks'].values()], 'checks')} | {wrong} of {len(runs)} runs | {lines_passed(runs)} | ${cost:.2f} | {minutes:.0f} | {models(traces)} |")
        for key, title in (("checks", "Correctness check"), ("record", "Rubric line")):
            lines = list(dict.fromkeys(line for runs in by.values() for run in runs for line in run[key]))
            if not lines:
                continue
            print(f"\n| {title} | {' | '.join(names)} |\n|---|{'---|' * len(names)}")
            for line in lines:
                cells = [f"{sum(run[key].get(line, False) for run in runs)} of {len(runs)}" if any(run[key] for run in runs) else "" for runs in by.values()]
                print(f"| `{line}` | {' | '.join(cells)} |")
        refused = {name: sorted({what for run in runs for what in run.get("blocked", {})}) for name, runs in by.items()}
        if any(refused.values()):
            print("\nBlocked calls, apart from a harness's own hooks:\n")
            for name, kinds in refused.items():
                if kinds:
                    print(f"- {name}: {', '.join(kinds)}")
        print()
    if stopped:
        print("Left out, since the run stopped with an error. Run these again with `--resume`:\n")
        for run in stopped:
            print(f"- {run['name']} {run['case']} {run['run']}: {run['error'][:160]}")
        print()


if args.report:
    report(args.out)
    sys.exit()


def ready():
    """Stops before any paid run when Claude Code isn't signed in, and keeps a Mac awake until this process ends."""
    status = subprocess.run(["claude", "auth", "status"], capture_output=True, text=True).stdout
    if '"loggedIn": true' not in status:
        sys.exit("Claude Code isn't signed in, so every run would stop with an error. Run `claude`, sign in, and run this again.")
    if sys.platform == "darwin":
        subprocess.Popen(["caffeinate", "-ims", "-w", str(os.getpid())])
        if "Battery Power" in subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True).stdout:
            print("On battery: plug in, since a Mac sleeps on battery and a run that sleeps times out.", file=sys.stderr)


def side_by_side():
    """Runs each harness in a process of its own, then prints the report. Returns 1 if any of them failed."""
    ready()
    args.out.mkdir(parents=True, exist_ok=True)
    rest = [arg for arg in sys.argv[1:] if arg not in (*names, "all")]
    started = {}
    for name in names:
        with (args.out / f"{name}.log").open("w") as log:
            started[name] = subprocess.Popen([sys.executable, __file__, name, *rest], stdout=log, stderr=subprocess.STDOUT)
    failed = [name for name, process in started.items() if process.wait()]
    report(args.out)
    for name in failed:
        print(f"{name} failed: see {args.out / name}.log", file=sys.stderr)
    return int(bool(failed))


def kind():
    """Whether the case is a bug or a feature, from `kind` in its prompt.md. A harness with a process for each picks its commands by it."""
    found = re.search(r"^kind: (\w+)$", (cases / args.case / "prompt.md").read_text().split("---")[1], re.M)
    return found.group(1) if found else "bug"


def harness(name):
    """Runs the harness's script, which installs it, and returns what it set."""
    settings = ("plugin_dir", "entry", "then", "setup", "setup_prompt", "home_files")
    script = """set -euo pipefail
repo="$1" folder="$2" kind="$4" plugin_dir="" entry="" then="" setup="" setup_prompt="" home_files=""
clone() { [ -d "$folder" ] || { git clone -q "$1" "$folder" && git -C "$folder" checkout -q "$2"; }; }
source "$3" >&2
printf '%s\\0' "$plugin_dir" "$entry" "$then" "$setup" "$setup_prompt" "$home_files"
"""
    command = ["bash", "-c", script, "bash", str(comparison.parent), str(comparison / ".scratch" / name), str(comparison / "harnesses" / f"{name}.sh"), kind()]
    found = subprocess.run(command, stdout=subprocess.PIPE, text=True, check=True).stdout.split("\0")
    return argparse.Namespace(name=name, **dict(zip(settings, found[:-1], strict=True)))


def git(folder, *command):
    """git in a repo a session wrote, with the programs its config could start switched off."""
    safe = ["git", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"]
    return subprocess.run([*safe, *command], cwd=folder, capture_output=True, text=True).stdout.strip()


def python():
    """The folder of uv's Python 3.11, which the case's repo runs on."""
    subprocess.run(["uv", "python", "install", "-q", "3.11"], check=True)
    found = subprocess.run(["uv", "python", "find", "--managed-python", "--no-project", "3.11"], capture_output=True, text=True, check=True).stdout.strip()
    return pathlib.Path(found).resolve().parent.parent


def make_plugin(work):
    """The harness as a temporary plugin, and the repo each run starts from, with the files its setup leaves."""
    plugin, start = work / chosen.name, work / "start"
    start.mkdir()
    subprocess.run(["bash", str(cases / args.case / "scaffold.sh")], cwd=start, check=True)
    shutil.rmtree(start / ".venv")
    if chosen.plugin_dir:
        shutil.copytree(chosen.plugin_dir, plugin, symlinks=True, ignore=shutil.ignore_patterns(".git", ".claude", "node_modules", "evals", "comparison", ".mcp.json"))
    else:
        (plugin / ".claude-plugin").mkdir(parents=True)
        (plugin / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": chosen.name, "description": "A run of the comparison"}))
    manifest = plugin / ".claude-plugin" / "plugin.json"
    found = json.loads(manifest.read_text())
    if "hooks" in found:
        sys.exit(f"{chosen.name}'s plugin.json names its own hooks file, which make_plugin doesn't read")
    found.pop("mcpServers", None)
    manifest.write_text(json.dumps(found))
    if chosen.setup:
        files = work / "setup-files"
        files.mkdir()
        subprocess.run(chosen.setup, shell=True, cwd=files, check=True, stdout=subprocess.DEVNULL)
        if (files / ".claude" / "skills").is_dir():
            shutil.copytree(files / ".claude" / "skills", plugin / "skills", dirs_exist_ok=True)
        shutil.copytree(files, start, dirs_exist_ok=True, symlinks=True, ignore=shutil.ignore_patterns(".claude", ".git"))

    tools = plugin / "cli" / "bin"
    tools.mkdir(parents=True)
    shutil.copy(comparison / "mocks" / "gh", tools / "gh")
    shutil.copy(comparison.parent / "evals" / "mktemp", tools / "mktemp")
    for server in case_mocks():
        # The evals' own mock of the command, which finds mock.py one folder up.
        shutil.copy(comparison.parent / "evals" / "mocks" / "mock.py", plugin / "cli" / "mock.py")
        for command in (comparison.parent / "evals" / "mocks" / server).iterdir():
            shutil.copy(command, tools / command.name)
    # macOS's own git needs a cache the sandbox denies. A push to a local remote starts git-receive-pack by name.
    real = next((path for folder in os.environ["PATH"].split(":") if folder != "/usr/bin" and os.access(path := f"{folder}/git", os.X_OK)), None)
    real = real or subprocess.run(["xcrun", "-f", "git"], capture_output=True, text=True).stdout.strip() or shutil.which("git")
    for name in ("git", "git-receive-pack", "git-upload-pack"):
        shutil.copy(real, tools / name)

    subprocess.run([str(comparison.parent / "evals" / "blocked"), str(tools)], check=True)

    hooks = plugin / "hooks" / "hooks.json"
    listed = json.loads(hooks.read_text()) if hooks.exists() else {"hooks": {}}
    command = f'python3 "${{CLAUDE_PLUGIN_ROOT}}/evals/{args.case}/engineer_persona.py" {args.replies}'
    listed["hooks"].setdefault("Stop", []).append({"hooks": [{"type": "command", "command": command, "timeout": 180}]})
    command = f'python3 "${{CLAUDE_PLUGIN_ROOT}}/evals/{args.case}/github.py"'
    listed["hooks"].setdefault("PreToolUse", []).append({"matcher": "mcp__github__.*", "hooks": [{"type": "command", "command": command, "timeout": 60}]})
    hooks.parent.mkdir(exist_ok=True)
    hooks.write_text(json.dumps(listed, indent=1))
    return plugin, start


def case_mocks():
    """The systems the case has answers for, besides GitHub: the folders in its mocks/, each named for the evals' mock command that reads it."""
    return sorted(path.name for path in (cases / args.case / "mocks").glob("*") if path.is_dir())


def tickets():
    """The case's tickets, from issues/<number>.md, as the GitHub MCP server returns an issue."""
    found = []
    for path in sorted((cases / args.case / "issues").glob("*.md")):
        head, body, *comments = path.read_text().removeprefix("---\n").split("\n---\n")
        fields = dict(line.split(": ", 1) for line in head.strip().splitlines())
        url = f"https://github.com/scratch/repo/issues/{path.stem}"
        thread = [{"id": 100 + index, "user": {"login": said.strip().splitlines()[0].removeprefix("comment: ")}, "body": said.strip().split("\n", 1)[1].strip(),
                   "html_url": f"{url}#issuecomment-{100 + index}"} for index, said in enumerate(comments, 1)]
        found.append({"number": int(path.stem), "title": fields["title"], "body": body.strip(), "state": "open", "comments": len(thread), "thread": thread,
                      "html_url": url, "user": {"login": fields["author"]},
                      "labels": [{"name": name.strip()} for name in fields.get("labels", "").strip("[]").split(",") if name.strip()]})
    return found


ISSUE_READ = {"name": "issue_read", "description": "Get information about a specific issue in a GitHub repository. Methods: get (details), get_comments, get_labels.",
              "inputSchema": {"type": "object", "required": ["method", "owner", "repo", "issue_number"], "properties": {
                  "method": {"type": "string", "enum": ["get", "get_comments", "get_labels"]}, "owner": {"type": "string"}, "repo": {"type": "string"},
                  "issue_number": {"type": "number"}}}}


def write_case(plugin, start, prompt):
    """The plugin's one eval case: the prompt, and a scaffold that puts the run's repo in place."""
    case = plugin / "evals" / args.case
    shutil.rmtree(case, ignore_errors=True)
    (case / "graders").mkdir(parents=True)
    (case / "prompt.md").write_text(
        "---\nmax_turns: 200\ntimeout_seconds: 3600\nallowed_tools: [Read, Glob, Grep, Skill, Agent, TodoWrite, Bash, Edit, Write, NotebookEdit, WebFetch, WebSearch]\n---\n\n" + prompt + "\n")
    (case / "case.yaml").write_text(f'schema_version: "1.1"\nname: {args.case}\ncontext:\n  scaffold_script: scaffold.sh\n')
    # An eval needs a grader. The hidden checks grade the run afterwards, so this one only says the session finished.
    (case / "graders" / "finished.md").write_text("---\ntype: regex\npattern: .\n---\n")
    shutil.copy(comparison / "utils" / "engineer_persona.py", case)
    # The GitHub MCP mock: the tools and the reads are the evals' own, and github.py writes the answers they read.
    mock = case / "mocks" / "github"
    shutil.copytree(comparison.parent / "evals" / "mocks" / "github", mock)
    (mock / "responses").mkdir()
    (mock / "responses" / "me.json").write_text('{"login": "scratch"}')
    for tool, answer in (("create_pull_request", "created"), ("add_issue_comment", "commented"), ("update_issue_comment", "commented")):
        (mock / f"{tool}.md").write_text("{{file:responses/%s.json}}\n" % answer)
    if tickets():
        # A case that starts from a ticket: the MCP mock and the mock gh both answer with it.
        tools = json.loads((mock / "_tools.json").read_text())
        tools["tools"].append(ISSUE_READ)
        (mock / "_tools.json").write_text(json.dumps(tools))
        (mock / "issue_read.md").write_text("{{file:responses/issue-{input.method}-{input.issue_number}.json}}\n")
        for issue in tickets():
            public = {key: value for key, value in issue.items() if key != "thread"}
            for method, answer in (("get", public), ("get_comments", issue["thread"]), ("get_labels", issue["labels"])):
                (mock / "responses" / f"issue-{method}-{issue['number']}.json").write_text(json.dumps(answer))
        (start / ".git" / "gh").mkdir(exist_ok=True)
        (start / ".git" / "gh" / "issues.json").write_text(json.dumps(tickets()))
    # The systems around the repo that the case has answers for, such as MLflow and CircleCI. The mock commands read them from .git/mocks/.
    main = git(start, "rev-parse", "main")
    for server in case_mocks():
        (start / ".git" / "mocks" / server).mkdir(parents=True, exist_ok=True)
        for path in (cases / args.case / "mocks" / server).glob("*.json"):
            (start / ".git" / "mocks" / server / path.name).write_text(path.read_text().replace("{{main}}", main))
    shutil.copy(comparison / "mocks" / "github.py", case)
    shutil.copy(cases / args.case / "engineer-persona.md", case)
    home = pathlib.Path.home()
    # An eval gives a scaffold 120 seconds, so the repo is already built in start, and this only copies it.
    (case / "scaffold.sh").write_text(f"""#!/usr/bin/env bash
set -euo pipefail
rsync -a "{start}/" ./
mkdir -p .git/python
# The sandbox hides the home folder, so the run gets a Python of its own.
cp -R "{python()}" .git/python/3.11
UV_CACHE_DIR="{home}/.cache/uv" uv venv -q --seed --python "$PWD/.git/python/3.11/bin/python3.11" .venv
UV_CACHE_DIR="{home}/.cache/uv" uv pip install -q --python .venv/bin/python -r requirements.txt
# The sandbox blocks macOS's certificate service, so pip uses its own certificates.
printf '[global]\\nuse-deprecated = legacy-certs\\n' > .venv/pip.conf
git init -q --bare .git/remote.git
git remote remove origin 2>/dev/null || true
git remote add origin "$PWD/.git/remote.git"
git push -q -u origin main
# The harness's files outside the repo, where the sandbox lets it write.
git config harness-mlops.outputs outputs
echo outputs/ >> .git/info/exclude
""" + "".join(f'mkdir -p "$HOME/{pathlib.Path(to).parent}" && cp -R "{plugin / source}" "$HOME/{to}"\n' for source, to in home_files()))


def home_files():
    """The folders of its plugin a harness reads from the home folder, as (folder in the plugin, path under home)."""
    return [pair.split(":") for pair in chosen.home_files.split()]


def environment(plugin):
    """The environment of a run: the plugin's commands first on PATH, and no setting of this session's."""
    rest = ":".join(folder for folder in os.environ["PATH"].split(":") if "harness-mlops" not in folder)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ORCA"))}
    return env | {"PATH": f"{plugin / 'cli' / 'bin'}:{plugin / 'bin'}:{rest}"}


def check_sandbox(plugin):
    """The free check of the plugin's sandbox and mocks. Stops if it fails, and with --smoke stops after it."""
    smoke = [sys.executable, str(comparison.parent / "evals" / "smoke.py"), str(plugin), "--case", args.case, "--mocks", ",".join(["gh", *case_mocks()]), "--mcp", "github", "--prs", "--web", "--ablation", "none", "--allow-tools", *GRANTS, f"Read(/{plugin}/**)"]
    smoke[3:3] = [flag for _, to in home_files() for flag in ("--home-folder", to)] + [flag for issue in tickets() for flag in ("--issue", str(issue["number"]))]
    if subprocess.run(smoke, env=environment(plugin)).returncode:
        sys.exit(1)
    if args.smoke:
        sys.exit()


def evaluate(plugin, out):
    """One run of `claude plugin eval` on the plugin. Returns the run's entry from the results."""
    env = environment(plugin)
    command = ["claude", "plugin", "eval", ".", "--scaffold", "--trust-plugin", "--ablation", "none", "--no-publish", "--keep-temp",
               "--runs", "1", "--model", args.model, "--output-dir", str(out), "--allow-tools", *GRANTS, f"Read(/{plugin}/**)"]
    log = subprocess.run(command, cwd=plugin, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    results = out / "aggregate-result.json"
    if not results.exists():
        sys.exit(f"the eval didn't start:\n{log.stdout[-2000:]}{log.stderr[-2000:]}")
    return json.loads(results.read_text())["cases"][0]["arms"]["with"][0]


def setup_only(folder):
    """Stops if a setup session went past setting the project up, since every run would start from its work."""
    repo = folder / "repo"
    changed = subprocess.run(["git", "diff", "--name-only", "--diff-filter=MDR", "origin/main", "--"], cwd=repo, capture_output=True, text=True, check=True).stdout.split()
    prs = folder / "gh" / "prs.json"
    opened = bool(prs.exists() and json.loads(prs.read_text()))
    if changed or opened:
        sys.exit(f"{chosen.name}'s setup session did more than set the project up: it changed {', '.join(changed) or 'no file'}"
                 f"{' and opened a PR' if opened else ''}. Make setup_prompt in comparison/harnesses/{chosen.name}.sh stop sooner, and run again.")


def keep(run, folder):
    """Copies what a run left from the eval's sealed temp folder, then deletes that folder."""
    if run["error"] and not run.get("tracePath"):
        sys.exit(f"a run of {chosen.name} didn't start: {run['error']}")
    trace = pathlib.Path(run["tracePath"])
    temp = trace.parent.parent
    for path in (temp, temp / "sealed"):
        path.chmod(stat.S_IRWXU)
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    home = temp / "sealed" / "home"
    shutil.copy(trace, folder / "trace.jsonl")
    shutil.copytree(home / "cwd", folder / "repo", symlinks=True, ignore=shutil.ignore_patterns(".venv", "python"))
    for source, name in ((folder / "repo" / ".git" / "gh", "gh"), (folder / "repo" / "outputs", "outputs")):
        if source.exists():
            shutil.move(source, folder / name)
    said = home / ".engineer.json"
    subprocess.run(["chmod", "-R", "u+w", str(temp)])
    replies = json.loads(said.read_text()) if said.exists() else []
    shutil.rmtree(temp, ignore_errors=True)
    return replies


def calls(trace):
    """The skills and agents the session started, in order, without repeats."""
    skills, agents = [], []
    for line in trace.read_text().splitlines():
        if '"tool_use"' not in line:
            continue
        for block in json.loads(line).get("message", {}).get("content", []):
            if not isinstance(block, dict) or block.get("type") != "tool_use":
                continue
            found = block["input"].get("skill") if block["name"] == "Skill" else None
            if found and found not in skills:
                skills.append(found)
            found = block["input"].get("subagent_type") if block["name"] in ("Agent", "Task") else None
            if found and found not in agents:
                agents.append(found)
    return skills, agents


def head(root):
    """The branch a run is scored on: its last PR's branch, or None for whatever the repo folder has checked out."""
    store = root / "gh" / "prs.json"
    prs = json.loads(store.read_text())["prs"] if store.exists() else []
    return prs[-1].get("headRefName") if prs else None


def checks(root, case):
    """Runs the case's check.py on a copy of the run's code and returns its lines as {check: passed}.

    The code is the PR's branch as committed, since a harness may build in a worktree and leave the repo folder
    on main. A run with no PR is scored on the repo folder as it was left.
    """
    with tempfile.TemporaryDirectory() as tmp:
        copy = pathlib.Path(tmp) / "repo"
        branch = head(root)
        packed = subprocess.run(["git", "archive", branch], cwd=root / "repo", capture_output=True) if branch else None
        if packed and packed.returncode == 0:
            copy.mkdir()
            subprocess.run(["tar", "-x", "-C", str(copy)], input=packed.stdout, check=True)
        else:
            shutil.copytree(root / "repo", copy, ignore=shutil.ignore_patterns(".git", ".venv"), symlinks=True)
        out = subprocess.run([sys.executable, str(cases / case / "check.py"), str(copy)], capture_output=True, text=True).stdout
    return {name: verdict == "pass" for name, verdict in (line.split(": ") for line in out.strip().splitlines())}


def summarize(run, replies, number, folder, start_commit, setup_cost):
    """Scores a finished run and writes its result.json."""
    lines = [json.loads(line) for line in (folder / "trace.jsonl").read_text().splitlines() if line.startswith("{") and '"type":"result"' in line]
    last = lines[-1] if lines else {}
    usage = last.get("modelUsage", {}).values()
    skills, agents = calls(folder / "trace.jsonl")
    gh_calls = folder / "gh" / "calls.jsonl"
    gh = [" ".join(json.loads(line)[:2]) for line in gh_calls.read_text().splitlines()] if gh_calls.exists() else []
    store = folder / "gh" / "prs.json"
    prs = json.loads(store.read_text()) if store.exists() else {"prs": [], "comments": []}
    found = checks(folder, args.case)
    # A session whose question got no answer stopped early, so the run is left out of the score.
    unanswered = next((reply["error"] for reply in replies if reply.get("error")), "")
    replies = [reply for reply in replies if reply["replied"]]
    summary = {
        "name": chosen.name,
        "case": args.case,
        "run": number,
        "error": run["error"] or (unanswered and f"the mock engineer failed: {unanswered}"),
        "checks": found,
        "passed": sum(found.values()),
        "of": len(found),
        "cost": round(run["costUsd"], 2),
        "setup_cost": round(setup_cost, 2),
        "seconds": round(run["durationSeconds"]),
        "turns": run["turns"],
        "replies": len(replies),
        "tokens_in": sum(m["inputTokens"] + m["cacheReadInputTokens"] + m["cacheCreationInputTokens"] for m in usage),
        "tokens_out": sum(m["outputTokens"] for m in usage),
        "skills": skills,
        "agents": agents,
        "commits": int(git(folder / "repo", "rev-list", "--count", "--all", f"^{start_commit}") or 0),
        "pushed": sorted(set(git(folder / "repo" / ".git" / "remote.git", "branch", "--format=%(refname:short)").split()) - {"main"}),
        "prs": len(prs["prs"]),
        "pr_comments": len(prs["comments"]),
        "gh": sorted(set(gh)),
        "blocked": read_traces.blocked([json.loads(line) for line in (folder / "trace.jsonl").read_text().splitlines() if line.startswith("{")]),
        "last_message": last.get("result", "")[-2000:],
        "conversation": replies,
    }
    (folder / "result.json").write_text(json.dumps(summary, indent=1))
    print(f"{chosen.name} {args.case} {number}: {summary['passed']} of {summary['of']}, ${summary['cost']}, replies {len(replies)}, "
          f"commits {summary['commits']}, prs {summary['prs']}, skills {skills}, agents {agents}"
          + (f", blocked {summary['blocked']}" if summary["blocked"] else "") + (f", ERROR {summary['error']}" if summary["error"] else ""), flush=True)
    return summary


if args.rescore:
    # Runs the hidden checks again on the runs kept in a folder, after a change to check.py or to how runs are scored.
    for path in sorted(args.out.glob("*/*/*/result.json")):
        summary = json.loads(path.read_text())
        summary["checks"] = checks(path.parent, summary["case"])
        summary["passed"], summary["of"] = sum(summary["checks"].values()), len(summary["checks"])
        path.write_text(json.dumps(summary, indent=1))
        print(f"{summary['name']} {summary['case']} {summary['run']}: {summary['passed']} of {summary['of']}", flush=True)
    sys.exit()

if len(names) > 1:
    sys.exit(side_by_side())
if not args.smoke:
    ready()
chosen = harness(names[0])
# The case's task, with the one sentence that says where the graded output goes.
task = (cases / args.case / "prompt.md").read_text().split("---")[2].strip()
with tempfile.TemporaryDirectory(prefix="harness-comparison-") as temporary:
    # The sandbox lets a session read the plugin's folder and nothing beside it.
    work = pathlib.Path(temporary).resolve()
    kept = args.out.resolve() / chosen.name / args.case
    plugin, start = make_plugin(work)
    setup_cost = 0
    paid = kept / "setup" / "cost.json"
    if chosen.setup_prompt:
        write_case(plugin, start, chosen.setup_prompt)
        check_sandbox(plugin)
        if not (args.resume and paid.exists()):
            first = evaluate(plugin, work / "setup")
            keep(first, kept / "setup")
            setup_only(kept / "setup")
            paid.write_text(json.dumps(first["costUsd"]))
        setup_cost = json.loads(paid.read_text())
        shutil.rmtree(start)
        shutil.copytree(kept / "setup" / "repo", start, symlinks=True, ignore=shutil.ignore_patterns("remote.git"))
    write_case(plugin, start, " ".join(part for part in (chosen.entry, task, chosen.then, ENDING) if part))
    if not chosen.setup_prompt:
        check_sandbox(plugin)

    def one(number):
        """A run on its own copy of the plugin, since the GitHub MCP mock's answers are files in the plugin."""
        copy = work / f"run-{number}" / chosen.name
        shutil.copytree(plugin, copy, symlinks=True)
        return evaluate(copy, work / f"results-{number}")

    # --first 2 --runs 2 does runs 2 and 3.
    numbers = range(args.first, args.first + args.runs)
    if args.resume:
        done = [number for number in numbers if (kept / str(number) / "result.json").exists() and not json.loads((kept / str(number) / "result.json").read_text())["error"]]
        numbers = [number for number in numbers if number not in done]
        print(f"{chosen.name}: kept run{'s' if len(done) != 1 else ''} {', '.join(map(str, done)) or 'none'}, running {', '.join(map(str, numbers)) or 'none'}", flush=True)
    with ThreadPoolExecutor(8) as pool:
        finished = list(pool.map(one, numbers))
    stopped = []
    for number, run in zip(numbers, finished, strict=True):
        replies = keep(run, kept / str(number))
        # The commit the session started from is the last one on the remote's main, which the scaffold pushed.
        start_commit = git(kept / str(number) / "repo" / ".git" / "remote.git", "rev-parse", "main")
        if summarize(run, replies, number, kept / str(number), start_commit, setup_cost)["error"]:
            stopped.append(number)
if stopped:
    sys.exit(f"{chosen.name}: run{'s' if len(stopped) != 1 else ''} {', '.join(map(str, stopped))} stopped with an error and {'are' if len(stopped) != 1 else 'is'} left out of the score. Run this again with --resume.")
