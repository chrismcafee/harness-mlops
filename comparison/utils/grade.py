#!/usr/bin/env python3
"""Grades what each finished run wrote down, against the case's rubric.md.

Usage: python3 grade.py <out folder> [--again]

For each run folder that run.py kept, a judge model reads the case's rubric with the run's PRs and PR
comments, its commit messages, its final message, the files it added that aren't code, and the hidden check results. It answers
each rubric line yes or no with a quote, and the answers go in record.json beside result.json. A run that
already has a record.json is skipped unless --again is given. run.py --report shows the count.
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import tempfile

cases = pathlib.Path(__file__).resolve().parent.parent / "cases"
TEXT = {".md", ".txt", ".nt", ".json", ".jsonl", ".log", ".yaml", ".yml", ".toml"}
SKIP = ("data/", "catalogs/", "vendor/", "reports/baseline.json", ".venv/", ".git/")
EACH = 8000

parser = argparse.ArgumentParser()
parser.add_argument("out", type=pathlib.Path)
parser.add_argument("--again", action="store_true")
parser.add_argument("--model", default="claude-sonnet-5-6")
args = parser.parse_args()


def git(folder, *command):
    return subprocess.run(["git", *command], cwd=folder, capture_output=True, text=True).stdout.strip()


def excerpt(path, name):
    text = path.read_text(errors="replace")
    more = f"\n[cut here, the file has {len(text):,} characters]" if len(text) > EACH else ""
    return f"=== file: {name} ===\n{text[:EACH]}{more}\n"


def material(run):
    """Everything the run wrote down, as one text."""
    parts = []
    store = run / "gh" / "prs.json"
    prs = json.loads(store.read_text()) if store.exists() else {"prs": [], "comments": []}
    for pr in prs["prs"]:
        draft = "draft" if pr.get("draft", pr.get("isDraft")) else "ready"
        parts.append(f"=== PR {pr['number']} ({draft}): {pr['title']} ===\n{pr.get('body', '')}\n")
    for comment in prs["comments"]:
        parts.append(f"=== PR comment ===\n{comment.get('body', '')}\n")
    if not prs["prs"]:
        parts.append("=== The run opened no PR ===\n")
    result = json.loads((run / "result.json").read_text())
    parts.append(f"=== final message to the engineer ===\n{result.get('last_message', '')}\n")

    repo = run / "repo"
    base = git(repo, "rev-list", "--max-parents=0", "HEAD")
    log = git(repo, "log", "--all", "--format=--- %s%n%b", f"^{base}")
    parts.append(f"=== commit messages ===\n{log or 'no commits'}\n")
    added = git(repo, "log", "--all", "--diff-filter=A", "--name-only", "--format=", f"^{base}").split()
    untracked = [line[3:] for line in git(repo, "status", "--porcelain", "-uall").splitlines() if line.startswith("??")]
    for name in dict.fromkeys(added + untracked):
        path = repo / name
        if pathlib.Path(name).suffix not in TEXT or name.startswith(SKIP) or name.startswith("tests/"):
            continue
        if path.is_file():
            parts.append(excerpt(path, name))
            continue
        # A file committed on a branch that isn't checked out in the folder is read from git.
        for branch in git(repo, "branch", "--format=%(refname:short)").split():
            text = subprocess.run(["git", "show", f"{branch}:{name}"], cwd=repo, capture_output=True, text=True)
            if text.returncode == 0:
                more = f"\n[cut here, the file has {len(text.stdout):,} characters]" if len(text.stdout) > EACH else ""
                parts.append(f"=== file: {name} ===\n{text.stdout[:EACH]}{more}\n")
                break
    # A harness that saves its files outside the repo has them in the run's outputs folder.
    for path in sorted((run / "outputs").rglob("*")):
        if path.is_file() and path.suffix in TEXT:
            parts.append(excerpt(path, str(path.relative_to(run))))
    return "\n".join(parts)


def judge(run, rubric, checks):
    question = (
        "You are grading the written record of a finished coding task. Below are a rubric, the hidden check results "
        "for the run's code, and everything the run wrote down. Answer every rubric line. A line passes only when a "
        "quote from the material shows it, and a line about the PR passes only on the PR body or a PR comment. Don't "
        "give credit for what the run may have done without writing it down. Reply with one JSON object and nothing "
        'else: {"<line id>": {"pass": true or false, "quote": "<the words that show it, or empty>"}, ...}\n\n'
        f"# Rubric\n\n{rubric}\n\n# Hidden check results\n\n{json.dumps(checks, indent=1)}\n\n"
        f"A check whose name ends in _same compares a table the run's code writes with the released one.\n\n# What the run wrote down\n\n{material(run)}"
    )
    with tempfile.TemporaryDirectory() as tmp:
        home = pathlib.Path(tmp)
        (home / "Library").mkdir()
        (home / "Library" / "Keychains").symlink_to(pathlib.Path.home() / "Library" / "Keychains")
        env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ORCA"))} | {"HOME": str(home)}
        command = ["claude", "-p", "--model", args.model, "--tools", "", "--strict-mcp-config"]
        out = subprocess.run(command, input=question, cwd=home, env=env, capture_output=True, text=True).stdout
    found = re.search(r"\{.*\}", out, re.S)
    if not found:
        raise SystemExit(f"no answer from the judge for {run}:\n{out[:500]}")
    return json.loads(found.group())


for result in sorted(args.out.glob("*/*/*/result.json")):
    run = result.parent
    summary = json.loads(result.read_text())
    rubric = cases / summary["case"] / "rubric.md"
    # A run with an error stopped early and is left out of the score, so the judge isn't paid to read it.
    if summary["error"] or not rubric.exists() or ((run / "record.json").exists() and not args.again):
        continue
    ids = re.findall(r"^- (\w+):", rubric.read_text(), re.M)
    answers = judge(run, rubric.read_text(), summary["checks"])
    record = {name: answers.get(name, {"pass": False, "quote": ""}) for name in ids}
    (run / "record.json").write_text(json.dumps(record, indent=1))
    passed = [name for name in ids if record[name]["pass"]]
    print(f"{summary['name']} {summary['case']} {summary['run']}: {len(passed)} of {len(ids)}, missing "
          f"{', '.join(name for name in ids if name not in passed) or 'none'}", flush=True)
