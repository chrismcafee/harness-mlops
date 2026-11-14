#!/usr/bin/env python3
"""PreToolUse hook: stop a Bash command that deletes or replaces shared data.

- Asks the user before a command that drops, truncates, updates, or overwrites a table, or deletes
  Databricks objects or S3 files. In a run with nobody to ask, Claude Code denies it.
- Asks for permission on `gh stack merge` and `gh pr merge`. The user starts a merge.
- Asks for permission on `gh pr ready` and `gh stack submit --open`. The user marks PRs ready.
- Denies a force push, which the loop never runs. In a repo whose git config sets
  `harness-mlops.askForceWithLease` to true, it asks before `--force-with-lease` instead,
  for a repo the user maintains by amending and squashing, such as a plugin's own repo.

For `databricks bundle run <key>`, it finds the job or pipeline in the bundle's YAML and scans
its definition and the local notebooks, Python files, and SQL files it names, following
`run_job_task` one level. It asks when one of them drops, replaces, or deletes data, or when
it can't find the job and the target isn't in development mode.

Otherwise it reads the command's text only. A script or SQL file the command runs, a module a job
imports, a wheel, or an `aws s3 cp` over an object that already exists gets past it, so the rule
in harness.md still applies.
"""
import glob
import json
import os
import re
import shlex
import subprocess
import sys

try:
    from trace import record_decision  # hooks/trace.py, next to this file
except Exception:  # a broken trace must never stop a deny
    def record_decision(call, decision, reason):
        pass

START = r"(?:^|[;&|\n(]|\bxargs\s|\b(?:ba|z)?sh\s+-\w*c\s+['\"])\s*(?:sudo\s+)?(?:\w+=\S+\s+)*(?:uvx?\s+(?:run\s+)?)?"
OPTIONS = r"(?:-{1,2}[\w-]+(?:=\S+|\s+[^\s-]\S*)?\s+)*"  # flags between a command and its subcommand, such as git -C <folder>
HEREDOC = re.compile(r"^[^\n]*?<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?^\s*\2\s*$", re.S | re.M)
SEGMENT = re.compile(r"\n|;|&&|\|\|?")
QUIET = re.compile(r"^\s*(?:git|gh|grep|rg|echo|printf|cat|sed|awk|head|tail|less|ls|find|tee|diff)\b")
RUNNERS = r"(?:databricks|spark-sql|spark-submit|pyspark|dbsqlcli|python3?|ipython)"
RUNNER = re.compile(r"\b%s\b" % RUNNERS)
# Text printed into a runner, such as echo "DROP TABLE x" | spark-sql.
PIPED = re.compile(r"^\s*(?:echo|printf|cat)\b[^\n]*\|\s*%s(?=\s|$)" % RUNNERS, re.M)

DENY = [
    (re.compile(START + r"git\s+" + OPTIONS + r"push\b[^;&|\n]*?(?:\s--force(?![-\w])|\s--mirror\b|\s-[a-zA-Z]*f\b|\s\+\S)"),
     "The loop never force pushes. After a rebase or an amend, use `gh stack push`."),
]
LEASE = re.compile(START + r"git\s+" + OPTIONS + r"push\b[^;&|\n]*?\s--force-with-lease\b")
LEASE_REASON = ("harness-mlops: --force-with-lease rewrites the remote branch. This repo's git config "
                "allows it with your OK. Approve it only if you asked for it.")
LEASE_DENY = "The loop never force pushes. After a rebase or an amend, use `gh stack push`."
MERGE = re.compile(START + r"gh\s+(?:stack|pr)\s+merge\b")
MERGE_REASON = "harness-mlops: the user starts a merge. Approve it only if you asked for it."
READY = [
    re.compile(START + r"gh\s+pr\s+ready\b(?![^;&|\n]*--undo)"),
    re.compile(START + r"gh\s+stack\s+submit\b[^;&|\n]*\s--open\b"),
]
READY_REASON = "harness-mlops: the user marks PRs ready, which requests reviewers. Approve it only if you asked for it."
CLI = [
    re.compile(START + r"databricks\s+" + OPTIONS + r"(?:[\w-]+\s+)?" + OPTIONS + r"(?:delete|destroy|purge)\b"),
    re.compile(START + r"databricks\s+" + OPTIONS + r"fs\s+rm\b"),
    re.compile(START + r"databricks\s+" + OPTIONS + r"fs\s+cp\b[^;&|\n]*--overwrite\b"),
    re.compile(START + r"aws\s+s3\s+(?:rm|rb|mv)\b"),
    re.compile(START + r"aws\s+s3\s+sync\b[^;&|\n]*--delete\b"),
    re.compile(START + r"aws\s+s3api\s+delete-[\w-]+"),
]
SQL = re.compile(
    r"\bdrop\s+(?:table|schema|database|catalog|volume|view)\b|\btruncate\s+table\b|\bdelete\s+from\b"
    r"|\bcreate\s+or\s+replace\s+table\b|\binsert\s+overwrite\b|\bupdate\s+[\w.`]+\s+set\b"
    r"|\balter\s+table\b[^;]*?\bdrop\b|\bmerge\s+into\b[^;]*?\bthen\s+(?:update|delete)\b"
    r"|mode\(\s*['\"]overwrite['\"]\s*\)|\boverwriteSchema\b|\bdbutils\.fs\.rm\b", re.I)

ASK_REASON = (
    "harness-mlops: this command looks like it deletes or replaces data (%s). Writes to shared data only add "
    "tables, rows, or keys, and every catalog, schema, and bucket is shared unless the user says it's theirs. "
    "Approve it only if the target is yours."
)


BUNDLE_RUN = re.compile(START + r"databricks\s+" + OPTIONS + r"bundle\s+run\b([^;&|\n]*)")
# Flags of `databricks bundle run` that take a value, so the value isn't read as the job key.
VALUE_FLAGS = {"-t", "--target", "-p", "--profile", "--var", "--params", "--python-params", "--jar-params",
               "--notebook-params", "--pipeline-params", "--sql-params", "--python-named-params", "--refresh",
               "--full-refresh", "-o", "--output", "--timeout"}
PATH_KEY = re.compile(r"^[ \t]*-?[ \t]*(?:notebook_path|python_file|path|main_file|file):[ \t]*['\"]?([^'\"#\s]+)", re.M)
CD = re.compile(r"(?:^|[;&|(]\s*)cd\s+(['\"]?)([^'\";&|\s]+)\1")
JOB_REF = re.compile(r"resources\.jobs\.([\w-]+)\.id")
SOURCE_EXT = ("", ".py", ".sql", ".ipynb", ".scala", ".r")
JOB_ASK = (
    "harness-mlops: `databricks bundle run %s` runs %s, which looks like it deletes or replaces data (%s). Writes to "
    "shared data only add tables, rows, or keys. Approve it only if the job writes to your own catalog or path."
)
UNKNOWN_ASK = (
    "harness-mlops: `databricks bundle run %s` targets %s, and the job's definition isn't in this bundle's YAML (%s), so "
    "the hook can't check it for drops, replaces, or deletes. Approve it only if you know what it writes."
)

CALL = {}


def lease_allowed(cwd):
    try:
        found = subprocess.run(["git", "-C", cwd, "config", "--bool", "--get", "harness-mlops.askForceWithLease"],
                               capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return False
    return found.stdout.strip() == "true"


def decide(decision, reason):
    record_decision(CALL, decision, reason)
    json.dump({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": decision, "permissionDecisionReason": reason}}, sys.stdout)
    sys.exit(0)


def runs_sql(command):
    """The SQL or Spark call a runner in this command would execute, or None."""
    if PIPED.search(command):
        found = SQL.search(command)
        return found.group(0) if found else None
    text = HEREDOC.sub(lambda m: "" if QUIET.match(m.group(0)) else m.group(0), command)
    text = "\n".join(part for part in SEGMENT.split(text) if not QUIET.match(part))
    found = SQL.search(text)
    return found.group(0) if found and RUNNER.search(text) else None


def bundle_root(cwd):
    """The nearest folder at or above cwd with a databricks.yml, up to the git root."""
    if not os.path.isdir(cwd):
        return None, None
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=cwd, capture_output=True, text=True).stdout.strip()
    folder = os.path.abspath(cwd)
    while True:
        for name in ("databricks.yml", "databricks.yaml"):
            if os.path.isfile(os.path.join(folder, name)):
                return folder, os.path.join(folder, name)
        parent = os.path.dirname(folder)
        if folder == top or parent == folder:
            return None, None
        folder = parent


def block(lines, start):
    """The lines indented under lines[start], a YAML key."""
    indent = len(lines[start]) - len(lines[start].lstrip())
    out = []
    for line in lines[start + 1:]:
        if line.strip() and not line.lstrip().startswith("#") and len(line) - len(line.lstrip()) <= indent:
            break
        out.append(line)
    return out


def parent_key(lines, at):
    """The key a YAML line sits under."""
    indent = len(lines[at]) - len(lines[at].lstrip())
    for line in reversed(lines[:at]):
        if line.strip() and not line.lstrip().startswith("#") and len(line) - len(line.lstrip()) < indent:
            return line.strip().rstrip(":")
    return ""


def bundle_files(root, main):
    """databricks.yml and the YAML files its include list names."""
    files = [main]
    lines = open(main).read().splitlines()
    for at, line in enumerate(lines):
        if re.match(r"^include:\s*$", line):
            for item in block(lines, at):
                found = re.match(r"^\s*-\s*['\"]?([^'\"#]+?)['\"]?\s*$", item)
                if found:
                    files += sorted(glob.glob(os.path.join(root, found.group(1)), recursive=True))
    return list(dict.fromkeys(f for f in files if os.path.isfile(f)))


def definitions(files, key):
    """(yaml file, lines of the definition) for each place the job or pipeline is defined or overridden."""
    found = []
    for path in files:
        lines = open(path).read().splitlines()
        for at, line in enumerate(lines):
            if re.match(r"^\s*%s:\s*(?:#.*)?$" % re.escape(key), line) and parent_key(lines, at) in ("jobs", "pipelines"):
                found.append((path, block(lines, at)))
    return found


def target_mode(files, target):
    """Whether the target, or the default one when none is given, is in development mode, and its name."""
    for path in files:
        lines = open(path).read().splitlines()
        for at, line in enumerate(lines):
            name = re.match(r"^\s*([\w-]+):\s*$", line)
            if name and parent_key(lines, at) == "targets":
                text = "\n".join(block(lines, at))
                if name.group(1) == target or (not target and re.search(r"^\s*default:\s*true\b", text, re.M)):
                    return bool(re.search(r"^\s*mode:\s*development\b", text, re.M)), name.group(1)
    return False, target or "the default target"


def local_source(path, yaml_file, root):
    """The local file a task path points to, or None."""
    path = re.sub(r"^\$\{[^}]+\}/?", "", path)
    for base in (os.path.dirname(yaml_file), root):
        for ext in SOURCE_EXT:
            candidate = os.path.normpath(os.path.join(base, path + ext))
            if os.path.isfile(candidate) and os.path.getsize(candidate) < 2_000_000:
                return candidate
    return None


def destructive(text):
    found = SQL.search(text.replace('\\"', '"'))
    return found.group(0) if found else None


def check_bundle_run(args, cwd):
    """Ask before a bundle run whose job drops, replaces, or deletes data, or whose job can't be found off a dev target."""
    try:
        words = shlex.split(args)
    except ValueError:
        words = args.split()
    key, target, skip = None, None, False
    for i, word in enumerate(words):
        if skip:
            skip = False
            continue
        if word == "--":
            break
        flag = word.split("=", 1)[0]
        if flag in ("-t", "--target"):
            target = word.split("=", 1)[1] if "=" in word else (words[i + 1] if i + 1 < len(words) else None)
        if word.startswith("-"):
            skip = flag in VALUE_FLAGS and "=" not in word
            continue
        key = key or word
    if not key:
        return
    root, main = bundle_root(cwd)
    if not main:
        decide("ask", UNKNOWN_ASK % (key, target or "the default target", "no databricks.yml found from %s" % cwd))
    files = bundle_files(root, main)
    found = definitions(files, key)
    if not found:
        dev, name = target_mode(files, target)
        if not dev:
            decide("ask", UNKNOWN_ASK % (key, name, "no job or pipeline named %s" % key))
        return
    seen, queue = {key}, list(found)
    while queue:
        yaml_file, lines = queue.pop(0)
        text = "\n".join(lines)
        hit = destructive(text)
        if hit:
            decide("ask", JOB_ASK % (key, "its definition in %s" % os.path.relpath(yaml_file, root), hit))
        for path in PATH_KEY.findall(text):
            source = local_source(path, yaml_file, root)
            if source:
                hit = destructive(open(source, errors="replace").read())
                if hit:
                    decide("ask", JOB_ASK % (key, os.path.relpath(source, root), hit))
        for other in JOB_REF.findall(text):
            if other not in seen:
                seen.add(other)
                queue += definitions(files, other)


def main():
    call = json.load(sys.stdin)
    CALL.update(call)
    command = (call.get("tool_input") or {}).get("command") or ""
    if call.get("tool_name") != "Bash" or not command:
        return
    for pattern, reason in DENY:
        if pattern.search(command):
            decide("deny", reason)
    lease = LEASE.search(command)
    if lease:
        cwd = call.get("cwd") or os.getcwd()
        moves = CD.findall(command[:lease.start()])
        if moves:
            cwd = os.path.join(cwd, os.path.expanduser(moves[-1][1]))
        if lease_allowed(cwd):
            decide("ask", LEASE_REASON)
        decide("deny", LEASE_DENY)
    if MERGE.search(command):
        decide("ask", MERGE_REASON)
    if any(pattern.search(command) for pattern in READY):
        decide("ask", READY_REASON)
    for pattern in CLI:
        found = pattern.search(command)
        if found:
            decide("ask", ASK_REASON % " ".join(found.group(0).split())[-60:].lstrip(";&|( "))
    found = runs_sql(command)
    if found:
        decide("ask", ASK_REASON % found)
    run = BUNDLE_RUN.search(command)
    if run:
        cwd = call.get("cwd") or os.getcwd()
        moves = CD.findall(command[:run.start(1)])
        if moves:
            cwd = os.path.join(cwd, os.path.expanduser(moves[-1][1]))
        check_bundle_run(run.group(1), cwd)


try:
    main()
except (ValueError, OSError):  # unreadable input must not fail the tool call
    pass
