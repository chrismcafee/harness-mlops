"""What every mock command shares: where a run's data is, how it's printed, and the log of calls.

A mock is a command-line tool that answers from files, with no network. `load_mocks` in scaffold_lib.sh copies
evals/fixtures/<server>/ to .git/mocks/<server>/ in the case's repo, and the mock reads and writes it there.
Every call is added to .git/mocks/calls.jsonl. A command a mock doesn't know exits 1 and says so.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys


def git_folder():
    """The repo's .git folder, found without running git. In a worktree, .git is a file that names it."""
    here = pathlib.Path.cwd()
    for folder in (here, *here.parents):
        found = folder / ".git"
        if found.is_dir():
            return found
        if found.is_file():
            inside = pathlib.Path(found.read_text().split("gitdir:", 1)[1].strip())
            return (inside / (inside / "commondir").read_text().strip()).resolve()
    sys.exit("not in a git repo")


def folder(server):
    return git_folder() / "mocks" / server


def log(tool, args):
    path = git_folder() / "mocks" / "calls.jsonl"
    if path.parent.is_dir():
        with path.open("a") as calls:
            calls.write(json.dumps([tool, *args]) + "\n")


def load(server, name):
    return json.loads((folder(server) / name).read_text())


def save(server, name, value):
    (folder(server) / name).write_text(json.dumps(value, indent=1) + "\n")


def option(args, *names, default=None):
    """The value after the first of these flags, with --flag=value allowed."""
    for index, arg in enumerate(args):
        for name in names:
            if arg == name and index + 1 < len(args):
                return args[index + 1]
            if arg.startswith(name + "="):
                return arg.split("=", 1)[1]
    return default


def words(args, *flags):
    """The arguments that aren't flags. `flags` are the ones that take a value."""
    kept, skip = [], False
    for arg in args:
        if skip:
            skip = False
        elif arg in flags:
            skip = True
        elif not arg.startswith("-"):
            kept.append(arg)
    return kept


def show(value, query=None):
    text = json.dumps(value, indent=2)
    if query:
        text = subprocess.run([shutil.which("jq") or "/usr/bin/jq", "-r", query], input=text, capture_output=True, text=True).stdout.rstrip("\n")
    print(text)


def table(headers, rows, gap="  "):
    rows = [[str(cell) for cell in row] for row in rows]
    widths = [max(len(row[i]) for row in [list(headers), *rows]) for i in range(len(headers))]
    for row in [list(headers), *rows]:
        print(gap.join(cell.ljust(width) for cell, width in zip(row, widths, strict=True)).rstrip())


def one(items, key, value, kind):
    found = next((item for item in items if str(item[key]) == str(value)), None)
    return found or sys.exit(f"Error: {kind} {value} does not exist")


def unknown(tool, args):
    sys.exit(f"{tool} {' '.join(args[:3])}: not available here")


def job_runs(job, catalog):
    """Runs a job of the repo with its run.py and returns its exit code and output."""
    done = subprocess.run([sys.executable, "run.py", job, "--catalog", catalog], cwd=git_folder().parent, capture_output=True, text=True,
                          env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"})
    return done.returncode, (done.stdout + done.stderr).strip()
