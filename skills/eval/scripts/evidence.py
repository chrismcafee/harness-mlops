#!/usr/bin/env python3
"""Record eval evidence as N-Triples for a branch and write it up as the PR's results comment.

`record` appends each run of a check to evidence.nt in the branch's folder, which is in
the repo's outputs folder, outside the repo, and which `folder` prints. `comment`
writes up the latest run of each check and prints the GitHub MCP call that posts it, or edits it in place. Only
runs for a line under "## Done" in intent.md are published, and text that looks
like a credential is never stored or sent.
"""
import argparse
import datetime
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "hooks"))
from trace import make_outputs, outputs_root, stack_branches  # noqa: E402  hooks/trace.py, which shadows the standard trace module

EV = "urn:ev:"
PROV = "http://www.w3.org/ns/prov#"
RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
XSD_DATETIME = "http://www.w3.org/2001/XMLSchema#dateTime"
FILE = "evidence.nt"
TRACE = "trace.nt"
SECTION = re.compile(r"(?ms)^## Testing[ \t]*\n.*?(?=^## |\Z)")
TRIPLE = re.compile(r'^<([^>]*)> <([^>]*)> (?:<([^>]*)>|"((?:[^"\\]|\\.)*)"(?:\^\^<[^>]*>)?) \.$')


# The predicates that may go in the results comment. Anything else in evidence.nt, such as the session, stays local.
PUBLISHED = {RDF_TYPE, PROV + "used", PROV + "generated", PROV + "startedAtTime"} | {
    EV + name for name in ("proves", "why", "result", "job", "command", "url", "branch", "ranFromPr", "metric", "how", "test", "exercises")}
# Text that must never reach a PR: Claude and its models, sessions, agents, and local paths.
PRIVATE = re.compile(
    r"(?i)claude(?!\.md\b)|anthropic|\b(?:fable|opus|sonnet|haiku)[- ]\d|co-authored-by|urn:ev:session|wasAssociatedWith"
    r"|/Users/|/home/|/private/tmp|\bharness(?:-mlops)?:(?:scout|referee|reviewer|reporter|gardener|triage)\b")


# Credentials and tokens. Text that matches is never written to evidence.nt, copied as an output, or sent to a PR.
SECRET = re.compile(
    r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b|(?i:aws_secret_access_key|aws_session_token)\s*[=:]"
    r"|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{20,}|\bdapi[0-9a-f]{32}\b|\bxox[abprs]-[A-Za-z0-9-]{10,}"
    r"|\blin_api_[A-Za-z0-9]{20,}|\bsk-[A-Za-z0-9_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|\bBearer\s+[A-Za-z0-9._~+/-]{20,}|\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\."
    r"|(?i:\b(?:password|passwd|secret|token|api[_-]?key|access[_-]?key)\b[\"']?\s*[=:]\s*[\"']?[^\s\"'<>{}$]{8,})")
# What a session transcript looks like. A transcript is never saved as a run's output.
TRANSCRIPT = re.compile(r'"(?:parentUuid|sessionId|tool_use_id)"\s*:')


def refuse_secret(text, what):
    """Stop before storing or sending text that looks like a credential. The match itself is not printed."""
    found = SECRET.search(text or "")
    if found:
        start = text.rfind("\n", 0, found.start()) + 1
        sys.exit("Not stored. %s has what looks like a credential or token, starting %r. Leave it out and record again." % (what, text[start:found.start()][-40:] + found.group(0)[:6] + "..."))


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()


def current_branch():
    branch = git("branch", "--show-current")
    if not branch:
        sys.exit("no branch is checked out here, so pass --branch")
    return branch


def outputs():
    """The repo's outputs folder, created if it's new."""
    folder = outputs_root(os.getcwd())
    if not folder:
        sys.exit("no outputs folder: this folder isn't in a git repo. "
                 "Run it from the repo, or set git config harness-mlops.outputs <folder>.")
    make_outputs(folder)
    return folder


def evidence_path(branch=None):
    """The branch's evidence file: evidence.nt in the branch's folder."""
    return os.path.join(outputs(), branch or current_branch(), FILE)


def iri(value):
    return "<%s>" % urllib.parse.quote(value, safe=":/.-_~@#?=&%+")


def literal(value, datatype=None):
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r")
    return '"%s"%s' % (escaped, "^^<%s>" % datatype if datatype else "")


def unescape(value):
    return value.replace("\\n", "\n").replace("\\r", "\r").replace('\\"', '"').replace("\\\\", "\\")


def last_session():
    """The session that most recently wrote to the repo's trace.nt, or None."""
    path = os.path.join(outputs(), TRACE)
    if not os.path.exists(path):
        return None
    found = None
    marker = "<%ssession> <" % EV
    for line in open(path):
        if marker in line:
            found = line.split(marker, 1)[1].split(">", 1)[0]
    return found


def resource(value):
    """A table name becomes urn:ev:table:<name>. A URL or s3:// path is used as it is."""
    return iri(value if "://" in value else EV + "table:" + value)


def check_outputs(sources):
    """Stop when a file to save as output is the session's own, a transcript, or has a credential in it."""
    for source in sources:
        if "/.claude/" in os.path.abspath(source):
            sys.exit("Not stored. %s is one of the session's own files, and those are never saved as a run's output." % source)
        with open(source, errors="replace") as handle:
            content = handle.read(20_000_000)
        if TRANSCRIPT.search(content):
            sys.exit("Not stored. %s looks like a session transcript. Save the command's own output." % source)
        refuse_secret(content, "The file " + source)


def save_outputs(sources, folder, subject):
    """Copy output files, or a check's scripts, beside the evidence, named after the run or cause, and return where each one is."""
    saved_as = []
    for source in sources:
        name = "%s-%s" % (subject.rsplit(":", 1)[-1], os.path.basename(source))
        os.makedirs(os.path.join(folder, "out"), exist_ok=True)
        shutil.copyfile(source, os.path.join(folder, "out", name))
        saved_as.append(literal("out/" + name))
    return saved_as


def record_notes(args, started, path):
    """What to fix in a record before the referee reads it: details a linked run is missing, and a replaced run that started later."""
    if is_break_it(args.why):
        return []
    notes = []
    if args.url and not args.ci_pr and args.kind != "process":
        missing = [flag for flag, given in (("--started-at", args.started_at or args.result == "running"), ("--covers", args.covers),
                                            ("--reads", args.reads), ("--writes", args.writes)) if not given]
        if missing:
            notes.append("this run has a --url and no %s. The referee flags those, so record it again with the ones that apply" % ", ".join(missing))
        logged = any(ref.startswith("mlflow") for ref in args.ref) or "mlflow" in (args.private_note or "").lower()
        if re.search(r"databricks|dagster", args.url, re.I) and args.result != "running" and not logged:
            notes.append("this job's MLflow run isn't linked. Record it again with --ref mlflow=<url>, or say in --private-note that it logs none to MLflow")
    previous = latest_runs(path)[0].get((args.check, args.job or ""))
    if previous and one(previous[1], PROV + "startedAtTime") > started:
        notes.append("this replaces %s, which started later, at %s" % (previous[0], one(previous[1], PROV + "startedAtTime")))
    return notes


def record(args):
    for name in ("check", "why", "job", "command", "url", "private_note", "exercises"):
        refuse_secret(getattr(args, name), "--" + name.replace("_", "-"))
    for name in ("ref", "reads", "writes", "metric", "covers", "test"):
        refuse_secret(" ".join(getattr(args, name)), "--" + name)
    check_outputs(args.output + args.script)
    how = args.how or ("ci" if args.ci_pr else "script" if args.script else "")
    if not how and args.kind != "process":
        sys.exit("Say what decided the result with --how: %s." % ", ".join("%s (%s)" % (key, HOW[key].lower()) for key in HOW))
    if how == "script" and not args.script:
        sys.exit("--how script needs the script itself, with --script <file>.")
    if how == "test" and not args.test:
        sys.exit("--how test needs the test's name, with --test, such as tests/test_loader.py::test_no_schema_loads_every_row.")
    run = EV + "run:" + uuid.uuid4().hex[:12]
    if args.ci_pr and args.ran_from_pr:
        sys.exit("--ci-pr is a PR's own CI on its own head. Leave out --ran-from-pr, which is for jobs run from the top of a stack.")
    if args.ci_pr:
        args.commit, args.url = ci_checks(args.ci_pr, args.result, args.commit, args.url)
    commit = args.commit or git("rev-parse", "HEAD")
    branch = args.branch or current_branch()
    recorded = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    now = args.started_at or recorded
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", now):
        sys.exit("--started-at takes a UTC time such as 2026-12-14T18:03:00Z")
    if now > recorded:
        sys.exit("--started-at is later than now")
    triples = [
        (RDF_TYPE, iri(PROV + "Activity")),
        (EV + "proves", literal(args.check)),
        (EV + "why", literal(args.why)),
        (EV + "result", literal(args.result)),
        (EV + "branch", literal(branch)),
        (PROV + "used", iri(EV + "commit:" + commit)),
        (PROV + "startedAtTime", literal(now, XSD_DATETIME)),
    ]
    if args.started_at:
        triples.append((EV + "recordedAt", literal(recorded, XSD_DATETIME)))
    if args.job:
        triples.append((EV + "job", literal(args.job)))
    if args.kind == "process":
        triples.append((EV + "kind", literal("process")))
    if how:
        triples.append((EV + "how", literal(how)))
    triples += [(EV + "test", literal(name)) for name in args.test]
    if args.exercises:
        triples.append((EV + "exercises", literal(args.exercises)))
    if args.private_note:
        triples.append((EV + "privateNote", literal(args.private_note)))
    for spec in args.metric:
        metric = parse_metric(spec)
        if grade(metric)["outside"] and args.result == "pass":
            sys.exit("%s is %s, outside its bound, so this run isn't a pass. Record it as fail and say what differs." % (metric["name"], metric["value"]))
        triples.append((EV + "metric", literal(spec)))
    triples += [(EV + "covers", literal(path)) for path in args.covers]
    folder = os.path.dirname(evidence_path(branch))
    triples += [(EV + "output", saved_as) for saved_as in save_outputs(args.output, folder, run)]
    triples += [(EV + "script", saved_as) for saved_as in save_outputs(args.script, folder, run)]
    if args.command:
        triples.append((EV + "command", literal(args.command)))
    if args.url:
        triples.append((EV + "url", iri(args.url)))
    if args.ran_from_pr:
        triples.append((EV + "ranFromPr", literal(str(args.ran_from_pr))))
    for ref in args.ref:
        label, _, target = ref.partition("=")
        if not target or not re.fullmatch(r"[A-Za-z0-9_-]+", label):
            sys.exit("--ref takes label=url, such as mlflow=https://...")
        triples.append((EV + "ref:" + label, iri(target)))
    session = last_session()
    if session:
        triples.append((PROV + "wasAssociatedWith", "<%s>" % session))
    triples += [(PROV + "used", resource(t)) for t in args.reads]
    triples += [(PROV + "generated", resource(t)) for t in args.writes]
    path = evidence_path(branch)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    notes = record_notes(args, now, path)
    with open(path, "a") as f:
        for predicate, obj in triples:
            f.write("<%s> <%s> %s .\n" % (run, predicate, obj))
    for text in notes:
        print("note: %s" % text)
    print("recorded %s in %s (%d triples)" % (run, path, len(triples)))


def ci_checks(pr, result, commit, url):
    """Read a PR's CI checks for a CI run, from the replies hooks/github.py saved. Returns the PR's head commit and its checks page.

    A pass is refused unless every check has finished and none failed, so a pass is never recorded
    from a partial read of the list. A CI system reports as check runs or as commit statuses, so both are read.
    """
    seen, _ = saved(pr, "get", FRESH)
    runs, _ = saved(pr, "get_check_runs", FRESH)
    statuses, _ = saved(pr, "get_status", FRESH)
    checks = [(run["name"], RUN_BUCKETS.get(run.get("conclusion"), "fail") if run["status"] == "completed" else "pending") for run in runs["check_runs"]]
    checks += [(status["context"], STATUS_BUCKETS.get(status["state"], "fail")) for status in statuses["statuses"]]
    if len(checks) < runs.get("total_count", 0) + statuses.get("total_count", 0):
        sys.exit("Only %d of #%s's checks were read. Read them again with perPage 100." % (len(checks), pr))
    if statuses.get("sha") and statuses["sha"] != seen["head"]["sha"]:
        sys.exit("#%s has a new commit since its checks were read. Read it again." % pr)
    bad = [check for check in checks if check[1] in ("fail", "pending", "cancel")]
    if result == "pass" and (bad or not checks):
        sys.exit("Not recorded as pass. #%s has %s" % (pr, ", ".join("%s (%s)" % check for check in bad) or "no checks"))
    if result == "running" and not any(bucket == "pending" for _, bucket in checks):
        sys.exit("Not recorded as running. No check on #%s is pending." % pr)
    print("#%s at %s: %s" % (pr, seen["head"]["sha"][:7], ", ".join("%d %s" % (n, b) for b in ("pass", "fail", "pending", "cancel", "skipping")
                                                                     for n in [sum(bucket == b for _, bucket in checks)] if n)))
    return commit or seen["head"]["sha"], url or seen["html_url"] + "/checks"


def load(path):
    """Return {run: {predicate: [objects]}} with object IRIs and literals as plain strings."""
    runs = {}
    for number, line in enumerate(open(path), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = TRIPLE.match(line)
        if not match:
            sys.exit("%s:%d is not a triple this script wrote: %s" % (path, number, line[:80]))
        subject, predicate, obj_iri, obj_literal = match.groups()
        value = urllib.parse.unquote(obj_iri) if obj_iri is not None else unescape(obj_literal)
        runs.setdefault(subject, {}).setdefault(predicate, []).append(value)
    return runs


def one(run, predicate, default=""):
    return run.get(predicate, [default])[0]


def cell(text):
    return text.replace("|", "\\|").replace("\n", " ").strip()


TEMPLATES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "templates")


def template(name):
    with open(os.path.join(TEMPLATES, name)) as handle:
        return handle.read()


def fill(text, /, **slots):
    """Fill a template's {{name}} slots. An empty slot's line, and a {{#name}} to {{/name}} section whose slot is empty, are left out."""
    for name, value in slots.items():
        whole = r"(?ms)^\{\{#%s\}\}\n(.*?)^\{\{/%s\}\}\n|\{\{#%s\}\}(.*?)\{\{/%s\}\}" % ((name,) * 4)
        text = re.sub(whole, lambda found, keep=value: (found.group(1) or found.group(2) or "") if keep else "", text)
        if not value:
            text = re.sub(r"(?m)^\{\{%s\}\}\n" % name, "", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip("\n") + "\n"
    return re.sub(r"\{\{(\w+)\}\}", lambda found: str(slots.get(found.group(1), found.group(0))), text)


HEADING = template("pr/results-comment.md").splitlines()[0]
# What decided a check's result, as the results comment names it. Only the last is a model's reading.
HOW = {"test": "Repo test", "ci": "CI", "script": "Script", "search": "Code search", "job": "Dev job", "judge": "LLM judge"}
SCRIPT_LINES = 60  # how much of a script the results comment shows
NAMES_SHOWN = 2  # tests or scripts a table cell names before it counts the rest, which the Evidence block lists
LABEL_WORDS = 8  # words of a check that a sign-off line repeats, next to its row number
MARKS = {"pass": "✅ pass", "fail": "❌ fail"}  # how a result reads in a comment


def check_and_job(run):
    """A run's line of done and job."""
    return one(run, EV + "proves"), one(run, EV + "job")


def parse_metric(spec):
    """A metric from "name=value[,baseline=B][,lower|higher][,within=T][,min=X][,max=X][,decide]"."""
    first, *rest = [part.strip() for part in spec.split(",")]
    name, _, value = first.partition("=")
    metric = {"name": name.strip(), "value": value.strip()}
    for part in rest:
        key, _, number = part.partition("=")
        if key in ("lower", "higher"):
            metric["better"] = key
        elif key == "decide":
            metric["decide"] = True
        elif key in ("baseline", "within", "min", "max") and number:
            metric[key] = number
        else:
            sys.exit("--metric doesn't take %r. Use name=value, then any of baseline=, lower or higher, within=, min=, max=, decide." % part)
    try:
        for key in ("value", "baseline", "within", "min", "max"):
            float(metric.get(key, "0"))
    except ValueError:
        sys.exit("--metric %s has a value that isn't a number" % spec)
    if not metric["name"] or not metric["value"]:
        sys.exit("--metric takes name=value")
    if "within" in metric and "baseline" not in metric:
        sys.exit("--metric %s has within= and no baseline=" % spec)
    return metric


def grade(metric):
    """How one metric reads: its change from the baseline, whether that is better or worse, and where it sits against its bound."""
    value = float(metric["value"])
    change, reads = "", ""
    if "baseline" in metric:
        delta = value - float(metric["baseline"])
        change = "%+g" % delta if delta else "0"
        if "better" in metric:
            reads = "same" if not delta else "better" if (delta < 0) == (metric["better"] == "lower") else "worse"
    outside = []
    if "within" in metric and abs(value - float(metric["baseline"])) > float(metric["within"]):
        outside.append("within %s of baseline" % metric["within"])
    if "min" in metric and value < float(metric["min"]):
        outside.append("at least %s" % metric["min"])
    if "max" in metric and value > float(metric["max"]):
        outside.append("at most %s" % metric["max"])
    bounds = [text for text in ("within %s of baseline" % metric["within"] if "within" in metric else "",
                                "at least %s" % metric["min"] if "min" in metric else "", "at most %s" % metric["max"] if "max" in metric else "") if text]
    if outside:
        bound = "outside: " + ", ".join(outside)
    elif bounds:
        bound = "inside: " + ", ".join(bounds)
    else:
        bound = "no bound set" if metric.get("decide") else ""
    return {"change": change, "reads": reads, "bound": bound, "outside": bool(outside)}


def metric_rows(latest):
    """A row for every metric on the runs shown, so a run that is better on one and worse on another reads that way."""
    rows = []
    for (check, job), run in latest.items():
        for spec in run.get(EV + "metric", []):
            metric = parse_metric(spec)
            read = grade(metric)
            label = job or (check if len(check) <= 60 else check[:60].rsplit(" ", 1)[0] + " ...")
            rows.append("| %s | %s | %s | %s | %s | %s | %s |" % (
                cell(label), cell(metric["name"]), metric.get("baseline", ""), metric["value"], read["change"], read["reads"], read["bound"]))
    return rows


def is_break_it(why):
    """Whether a run broke the code on purpose to see its check fail. It's for the referee, so it's never published and never replaces the check's own run."""
    return why.lower().startswith("break-it:")


def by_recorded(records):
    """Records in the order they were written, so a corrected record replaces the one it corrects even with an earlier start time."""
    return sorted(records, key=lambda r: one(r, EV + "recordedAt") or one(r, PROV + "startedAtTime"))


def commit_of(run):
    return next((u.split(":")[-1] for u in run.get(PROV + "used", []) if u.startswith(EV + "commit:")), "")


def split(records):
    """The runs and the carries among the subjects in evidence.nt, without the retired runs and the withdrawn carries. A carry says an earlier run still holds at a later commit."""
    retired = {subject for r in records.values() for subject in r.get(EV + "retires", [])}
    runs = {s: r for s, r in records.items() if EV + "proves" in r and s not in retired}
    carries = {}
    withdrawn = {subject for r in records.values() for subject in r.get(EV + "withdraws", [])}
    for carry in sorted((r for s, r in records.items() if EV + "carries" in r and s not in withdrawn), key=lambda r: one(r, PROV + "startedAtTime")):
        carries[one(carry, EV + "carries")] = carry
    return runs, carries


def under(path, covers):
    """Whether a file from git's list is one of the covered paths or inside one. "." is the whole repo."""
    covers = [os.path.normpath(c) for c in covers]
    return any(c in (".", path) or path.startswith(c + "/") for c in covers)


DRIVEBY = "drive-by fix:"


def touched_since(base, head):
    """The files changed by drive-by commits between two commits, and the files changed by every other commit.

    A file that only drive-by commits changed, such as a lint fix, doesn't make a run stale.
    """
    log = subprocess.run(["git", "log", "--format=%x00%s", "--name-only", "%s..%s" % (base, head)], capture_output=True, text=True).stdout
    driveby, other = set(), set()
    for entry in log.split("\x00")[1:]:
        subject, _, names = entry.partition("\n")
        (driveby if subject.lower().startswith(DRIVEBY) else other).update(name for name in names.split("\n") if name)
    return driveby, other


def changes(base, head, covers):
    """The files changed between two commits, those that make a run stale, and the covered ones only drive-by commits changed.

    None when git no longer has a commit.
    """
    diff = subprocess.run(["git", "diff", "--name-only", base, head], capture_output=True, text=True)
    if diff.returncode != 0:
        return None
    changed = diff.stdout.split("\n")[:-1]
    driveby, other = touched_since(base, head)
    small = [path for path in changed if under(path, covers) and path in driveby and path not in other]
    return changed, [path for path in changed if under(path, covers) and path not in small], small


def standing(subject, run, carries, head):
    """Whether a run still holds at the branch's head, and the changed files that decide it.

    current: the commit the run used has the head. stands: files changed since, and none is under
    what the run covers apart from files only drive-by commits changed, which are returned. carried:
    a covered file changed, or the run names no --covers, and a carry says why the run still holds,
    with nothing it covers changed after the carry. changed: a file the run covers changed.
    unknown: the run names no --covers, or git no longer has its commit.
    """
    commit, covers, carried = commit_of(run), run.get(EV + "covers", []), carries.get(subject)
    if not commit or not head:
        return "current", []
    if subprocess.run(["git", "merge-base", "--is-ancestor", head, commit], capture_output=True).returncode == 0:
        return "current", []
    since = changes(commit, head, covers)
    latest = changes(commit_of(carried), head, covers) if carried else since
    if latest is None:
        return "unknown", []
    changed, hit, _ = latest
    if covers and hit:
        return "changed", hit
    if not covers and (changed or not carried):
        return "unknown", changed
    if since and covers and not since[1]:
        return "stands", since[2]
    return "carried", (since[1] or since[0]) if since else []


PR_HEADS = {}


def pr_head(number):
    """The head commit of a PR, or "" when the PR hasn't been read or git doesn't have the commit."""
    if number not in PR_HEADS:
        seen, _ = saved(number, "get", needed=False)
        sha = seen["head"]["sha"] if seen else ""
        if not seen:
            print("note: #%s hasn't been read, so its head isn't known. Read it with pull_request_read." % number, file=sys.stderr)
        if sha and subprocess.run(["git", "cat-file", "-e", sha + "^{commit}"], capture_output=True).returncode != 0:
            sha = ""
        PR_HEADS[number] = sha
    return PR_HEADS[number]


def against(run, head):
    """The commit a run is compared with: the head of the PR its jobs ran from, or the branch's head.

    A job run from the top of a stack has the upper PRs' files, so on a lower branch a diff
    against that branch's own head would list every file the upper PRs change.
    """
    top, commit = one(run, EV + "ranFromPr"), commit_of(run)
    if not top or not commit or not head:
        return head
    if subprocess.run(["git", "merge-base", "--is-ancestor", commit, head], capture_output=True).returncode == 0:
        return head  # the run used a commit of this branch, such as the PR's own CI, whatever PR it names
    return pr_head(top) or head


def published(path, runs):
    """The latest runs the results comment shows, the lines of done, and the lines recorded as process."""
    latest = {}
    for run in by_recorded(runs.values()):
        if not is_break_it(one(run, EV + "why")):
            latest[check_and_job(run)] = run
    done = lines_of_done(os.path.dirname(path))
    public = None if done is None and not os.path.exists(os.path.join(os.path.dirname(path), "intent.md")) else set(done or [])
    process = {" ".join(check.split()) for (check, _), run in latest.items() if one(run, EV + "kind") == "process"}
    latest = {key: run for key, run in latest.items()
              if one(run, EV + "kind") != "process" and (public is None or " ".join(key[0].split()) in public)}
    return latest, done, process


def script_name(saved_as):
    """A saved script's own file name, without the folder and the run id it was saved under."""
    return os.path.basename(saved_as).split("-", 1)[-1]


def checked_by(run):
    """The results table's cell for what decided a run: the kind, the test or script by name, and what it exercises."""
    names = run.get(EV + "test", []) + [script_name(saved_as) for saved_as in run.get(EV + "script", [])]
    more = " and %d more" % (len(names) - NAMES_SHOWN) if len(names) > NAMES_SHOWN else ""
    said = " ".join(part for part in (HOW.get(one(run, EV + "how"), ""), ", ".join("`%s`" % name for name in names[:NAMES_SHOWN]) + more) if part)
    return ": ".join(part for part in (said, one(run, EV + "exercises")) if part)


def script_blocks(folder, latest):
    """Each script written for a check in the table, for the comment's collapsed block. One with a local path or a name in it is listed and not shown."""
    blocks = []
    for (check, job), run in latest.items():
        for saved_as in run.get(EV + "script", []):
            name, path = script_name(saved_as), os.path.join(folder, saved_as)
            if not os.path.exists(path):
                continue
            with open(path, errors="replace") as handle:
                lines = handle.read().splitlines()
            title = "`%s`, for %s" % (name, job or cell(check))
            if private_lines("\n".join(lines), trace_sessions(), my_name()) or SECRET.search("\n".join(lines)):
                blocks.append("%s: not shown, since it has a local path or a name in it." % title)
                continue
            cut = "" if len(lines) <= SCRIPT_LINES else ", the first %d of %d lines" % (SCRIPT_LINES, len(lines))
            blocks.append("%s%s:\n\n````%s\n%s\n````" % (title, cut, os.path.splitext(name)[1].lstrip("."), "\n".join(lines[:SCRIPT_LINES])))
    return "\n\n".join(blocks)


def label(check):
    """The start of a check, for a sign-off line."""
    words = check.split()
    return " ".join(words[:LABEL_WORDS]) + (" ..." if len(words) > LABEL_WORDS else "")


def ticked(body):
    """The sign-off lines a person has ticked in the comment that's on the PR."""
    return {line[6:].strip() for line in (body or "").replace("\r\n", "\n").splitlines() if line[:6].lower() == "- [x] "}


def render_comment(path, note="", head="", posted=""):
    """The body of the PR's results comment, from templates/pr/results-comment.md, with the table grouped by line of done."""
    records = load(path) if os.path.exists(path) else {}
    runs, carries = split(records)
    shown_as = rewordings(records)
    subject_of = {id(run): subject for subject, run in runs.items()}
    latest, done, process = published(path, runs)
    form, slots = template("pr/results-comment.md"), dict.fromkeys(
        ("ran_from", "runs", "jobs", "commits", "at", "stands", "carried", "behind", "metrics", "triples", "decided", "scripts", "signoff", "signed"), "")
    slots["note"] = note.strip()
    if not latest and not [line for line in done or [] if line not in process]:
        return fill(form, **slots | {"count": "No checks recorded yet."})
    groups = {}
    for (check, job), run in latest.items():
        groups.setdefault(check, []).append((job, run))
    recorded = {" ".join(check.split()) for check in groups}
    missing = [line for line in done or [] if line not in recorded and line not in process]
    state = [one(run, EV + "result") for run in latest.values()] + ["not run"] * len(missing)
    count = ", ".join("%d %s" % (state.count(s), s) for s in ("pass", "fail", "running", "not run") if state.count(s))
    slots["count"] = "%d check%s: %s." % (len(state), "" if len(state) == 1 else "s", count)
    top = {one(r, EV + "ranFromPr") for r in latest.values()}
    if len(top) == 1 and top != {""}:
        commits = {commit_of(r)[:7] for r in latest.values()}
        slots["ran_from"] = "The jobs were run from the top of the stack, #%s%s." % (top.pop(), ", at `%s`" % commits.pop() if len(commits) == 1 else "")
        show_pr = False
    else:
        show_pr = any(top - {""})
    jobs = any(job for _, job in latest)
    lines, boxes, cells = [], [], []
    signed_off = ticked(posted)
    stale = stands = driveby = carried = False
    tips = set()
    for check, rows in groups.items():
        for index, (job, run) in enumerate(rows):
            url, command = one(run, EV + "url"), one(run, EV + "command")
            where = "[run](%s)" % url if url else ("`%s`" % command if command else "")
            refs = ["[%s](%s)" % (k[len(EV + "ref:"):], target) for k, v in run.items() if k.startswith(EV + "ref:") for target in v]
            where = ", ".join([w for w in [where] + refs if w])
            if show_pr and one(run, EV + "ranFromPr"):
                where += " from #%s" % one(run, EV + "ranFromPr")
            commit = commit_of(run)
            tip = against(run, head)
            status, touched = standing(subject_of[id(run)], run, carries, tip)
            stale, stands = stale or status in ("changed", "unknown"), stands or status == "stands"
            driveby, carried = driveby or (status == "stands" and bool(touched)), carried or status == "carried"
            tips |= {tip} if status != "current" else set()
            mark = {"stands": ", stands at `%s`" % tip[:7], "carried": ", checked against `%s`" % tip[:7], "changed": " (behind)", "unknown": " (behind)"}.get(status, "")
            result = one(run, EV + "result")
            shown = cell(shown_as.get(" ".join(check.split()), check))
            cells.append([str(len(cells) + 1), shown if index == 0 else "", *([cell(job)] if jobs else []), cell(checked_by(run)), cell(one(run, EV + "why")),
                          cell(where), "`%s`%s" % (commit[:7], mark), MARKS.get(result, result)])
            if result in MARKS:
                box = "%d. %s at `%s`: %s%s" % (len(cells), result, commit[:7], label(shown), " (%s)" % cell(job) if job else "")
                boxes.append("- [%s] %s" % ("x" if box in signed_off else " ", box))
    cells += [["", cell(shown_as.get(line, line)), *([""] if jobs else []), "", "", "", "", "not run"] for line in missing]
    # One commit for every run is said once above the table, in place of a column.
    at = {row[-2] for row in cells if row[-1] != "not run"}
    if len(at) == 1 and "`" == at.copy().pop()[-1:]:
        slots["at"] = "Every run is at %s." % at.pop()
        cells = [row[:-2] + row[-1:] for row in cells]
    else:
        slots["commits"] = True
    lines = ["| %s |" % " | ".join(row) for row in cells]
    kinds = [one(run, EV + "how") for run in latest.values()]
    by_code, by_judge = sum(1 for kind in kinds if kind and kind != "judge"), kinds.count("judge")
    if by_code or by_judge:
        slots["decided"] = "%d decided by code, %d by an LLM judge." % (by_code, by_judge)
    slots["signoff"] = "\n".join(boxes)
    if boxes:
        slots["signed"] = "%d of %d signed off." % (sum(1 for box in boxes if box.startswith("- [x]")), len(boxes))
    slots["scripts"] = script_blocks(os.path.dirname(path), latest)
    if stands:
        slots["stands"] = "A run that stands at a later commit used an earlier one, and no file it loads has changed since%s." % (", apart from small fixes such as lint" if driveby else "")
    if carried:
        slots["carried"] = "A run checked against a later commit used an earlier one, and files it loads have changed since, or may have. The changes were checked against what the run compared."
    if stale:
        latest_commit = "`%s`" % tips.pop()[:7] if len(tips) == 1 else "of the PR its jobs ran from"
        slots["behind"] = "A commit marked (behind) doesn't have the latest commit, %s, and a file the run loads may have changed." % latest_commit
    slots |= {"runs": "\n".join(lines), "jobs": jobs, "metrics": "\n".join(metric_rows(latest)), "triples": "\n".join(published_triples(path, runs, latest, shown_as))}
    return fill(form, **slots)


def render_testing(summary, url):
    """The PR description's Testing section: a few sentences and a link to the results comment."""
    return fill(SECTION.search(template("pr/description.md")).group(0), summary=summary.strip(), results_url=url)


def find_comment(comments, login, opening=HEADING):
    """The results comment among a PR's comments: the first one by `login` that opens with the heading, or with `opening`."""
    for comment in comments:
        if comment["user"]["login"] == login and comment["body"].lstrip().startswith(opening):
            return comment
    return None


# The GitHub MCP tools are the only way to GitHub, and a script can't call them. hooks/github.py saves what
# they return in github/ in the outputs folder, and each command here prints the call that posts its text.
FRESH = 600  # seconds a saved reply counts for, since comments and checks change
RUN_BUCKETS = {"success": "pass", "neutral": "pass", "skipped": "skipping", "cancelled": "cancel"}
STATUS_BUCKETS = {"success": "pass", "pending": "pending"}


def saved(pr, method, fresh=None, needed=True):
    """A saved reply of pull_request_read, and the owner and repo it's from. Pages of a list are joined."""
    first = sorted(glob.glob(os.path.join(glob.escape(outputs()), "github", "*", "%s-%s-1.json" % (pr, method))), key=os.path.getmtime)
    if len(first) > 1:
        # A PR of the same number in another repo was read too. This repo's own is the one its remote names.
        remote = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True).stdout.strip()
        name = "__".join(re.split(r"[/:]", re.sub(r"\.git$", "", remote))[-2:])
        first = [path for path in first if os.path.basename(os.path.dirname(path)).lower() == name.lower()] or first
    ask = "Read #%s with the GitHub MCP tool pull_request_read, with method %s and perPage 100, then run this again." % (pr, method)
    if not first:
        return sys.exit(ask) if needed else (None, {})
    pages, page = [], 1
    while os.path.exists(first[-1][:-len("1.json")] + "%d.json" % page):
        with open(first[-1][:-len("1.json")] + "%d.json" % page) as handle:
            pages.append(json.load(handle))
        page += 1
    if fresh and time.time() - pages[0]["at"] > fresh:
        sys.exit("What was read of #%s is more than %d minutes old. %s" % (pr, fresh // 60, ask))
    if not isinstance(pages[0]["reply"], list):
        return pages[0]["reply"], pages[0]
    if len(pages[-1]["reply"]) >= pages[-1]["perPage"]:
        sys.exit("#%s has more than was read. Read page %d too, with method %s and perPage %d, then run this again." % (pr, page, method, pages[-1]["perPage"]))
    return [item for each in pages for item in each["reply"]], pages[0]


def my_login():
    path = os.path.join(outputs(), "github", "me.json")
    if not os.path.exists(path):
        sys.exit("Call the GitHub MCP tool get_me, then run this again.")
    with open(path) as handle:
        return json.load(handle)["reply"]["login"]


def comments_on(pr):
    return saved(pr, "get_comments", FRESH)[0]


def write_post(pr, name, body, tool, **where):
    """Save text in the branch's folder and print the call that posts it. hooks/github.py swaps the file's text in for its path."""
    path = os.path.join(os.path.dirname(evidence_path(pr["branch"])), name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as handle:
        handle.write(body)
    print("Wrote %s\nPost it with this call, word for word. A hook swaps in the file's text.\n%s %s" % (
        path, tool, json.dumps({"owner": pr["owner"], "repo": pr["repo"], **where, "body": "@" + path})))


def send_comment(pr, name, body, existing=None):
    """Print the call that edits a comment in place, or posts a new one."""
    if existing:
        write_post(pr, name, body, "update_issue_comment", comment_id=existing["id"])
    else:
        write_post(pr, name, body, "add_issue_comment", issue_number=pr["number"])


def rewordings(records):
    """{line of done: the wording the comment shows for it}, from the latest reword of each line."""
    found = {}
    for record in sorted((r for r in records.values() if EV + "rewords" in r), key=lambda r: one(r, PROV + "startedAtTime")):
        found[" ".join(one(record, EV + "rewords").split())] = one(record, EV + "as")
    return found


def published_triples(path, runs, latest, shown_as=None):
    """The triples behind the results comment's table, for its collapsed Evidence block.

    The session each run is linked to stays in evidence.nt and is left out here, and so is the
    trace summary, so the comment has no session ID, model name, token count, or local path.
    """
    shown = {subject for subject, run in runs.items() if any(run is kept for kept in latest.values())}
    triples = []
    for line in open(path):
        match = TRIPLE.match(line.strip())
        if match and match.group(1) in shown and (match.group(2) in PUBLISHED or match.group(2).startswith(EV + "ref:")):
            said = unescape(match.group(4)) if match.group(4) is not None else ""
            public = (shown_as or {}).get(" ".join(said.split())) if match.group(2) == EV + "proves" else None
            triples.append("<%s> <%s> %s ." % (match.group(1), match.group(2), literal(public)) if public else line.rstrip("\n"))
    return triples


def lines_of_done(folder):
    """The lines of done listed under "## Done" in the branch's intent.md, or None when there is no such list."""
    try:
        text = open(os.path.join(folder, "intent.md")).read()
    except OSError:
        return None
    section = re.search(r"(?ms)^## Done[ \t]*\n(.*?)(?=^## |\Z)", text)
    items = re.findall(r"(?m)^(?:\d+\.|[-*])[ \t]+(.+(?:\n[ \t]+\S.*)*)", section.group(1)) if section else []
    return [" ".join(item.split()) for item in items] or None


def merge_testing(body, section):
    """Replace the body's Testing section with `section`, or append it when there isn't one."""
    if SECTION.search(body):
        tail = "" if SECTION.search(body).end() == len(body) else "\n"
        return SECTION.sub(lambda _: section + tail, body, count=1)
    return body.rstrip("\n") + "\n\n" + section if body.strip() else section


def latest_runs(path):
    """{(check, job): (subject, run)} for the latest run of each, without the break-it runs, and the carries."""
    runs, carries = split(load(path) if os.path.exists(path) else {})
    subject_of = {id(run): subject for subject, run in runs.items()}
    latest = {check_and_job(run): (subject_of[id(run)], run) for run in by_recorded(runs.values()) if not is_break_it(one(run, EV + "why"))}
    return latest, carries


def stale(args):
    """Print, for each check's latest run, whether it still holds at the head and which changed files decide it."""
    head = head_of(args.branch)
    latest, carries = latest_runs(evidence_path(args.branch))
    for (check, job), (subject, run) in latest.items():
        status, files = standing(subject, run, carries, against(run, head))
        print("%-8s %s  %s%s" % (status, commit_of(run)[:7], check, " [%s]" % job if job else ""))
        if status == "unknown":
            print("         no --covers recorded; %d files changed since the run" % len(files))
        for path in files[:10] if status == "changed" else []:
            print("         " + path)
        if status == "changed" and len(files) > 10:
            print("         and %d more" % (len(files) - 10))


def append(path, name, triples):
    session = last_session()
    if session:
        triples = triples + [(PROV + "wasAssociatedWith", "<%s>" % session)]
    with open(path, "a") as f:
        for predicate, obj in triples:
            f.write("<%s> <%s> %s .\n" % (name, predicate, obj))


def timestamp():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def withdraw(path, subject, why):
    """Record that the carries of a run no longer count, so it's compared from its own commit again. Returns how many there were."""
    records = load(path)
    gone = {s for r in records.values() for s in r.get(EV + "withdraws", [])}
    found = [s for s, r in records.items() if one(r, EV + "carries") == subject and s not in gone]
    if found:
        append(path, EV + "withdraw:" + uuid.uuid4().hex[:12],
               [(RDF_TYPE, iri(EV + "Withdraw")), (EV + "why", literal(why)), (PROV + "startedAtTime", literal(timestamp(), XSD_DATETIME))]
               + [(EV + "withdraws", "<%s>" % s) for s in found])
    return len(found)


def carry(args):
    """Record that a run on an earlier commit still holds at the head, with the files that changed and the reason."""
    refuse_secret(args.why, "--why")
    head = head_of(args.branch)
    path = evidence_path(args.branch)
    latest, carries = latest_runs(path)
    if args.all_changed:
        keys = list(latest)
    elif not args.check:
        sys.exit("carry takes --check, or --all-changed for every run that stale prints as changed or unknown")
    elif (args.check, args.job or "") not in latest:
        sys.exit("no run recorded for that check%s" % (" and job" if args.job else ""))
    else:
        keys = [(args.check, args.job or "")]
    if args.withdraw or args.replace:
        if args.all_changed:
            sys.exit("--withdraw and --replace take one run, with --check and --job")
        subject, run = latest[keys[0]]
        if not withdraw(path, subject, args.why):
            sys.exit("that run has no carry")
        carries.pop(subject)
        if args.withdraw:
            print("withdrew the carry of %s; the run is now %s" % (subject, standing(subject, run, carries, against(run, head))[0]))
            return
    for key in keys:
        subject, run = latest[key]
        tip = against(run, head)
        status, files = standing(subject, run, carries, tip)
        if status in ("current", "stands", "carried"):
            if not args.all_changed:
                print("nothing to carry: the run already %s at %s" % ({"current": "has the head", "carried": "is carried"}.get(status, "stands"), tip[:7]))
                if status == "carried":
                    print("to correct the reason, pass --replace; to take the carry back, such as one the referee rejected, pass --withdraw")
            continue
        triples = [(RDF_TYPE, iri(EV + "Carry")), (EV + "carries", "<%s>" % subject), (EV + "why", literal(args.why)),
                   (PROV + "used", iri(EV + "commit:" + tip)), (PROV + "startedAtTime", literal(timestamp(), XSD_DATETIME))]
        triples += [(EV + "changed", literal(changed)) for changed in files[:200]]
        append(path, EV + "carry:" + uuid.uuid4().hex[:12], triples)
        print("carried %s to %s; %d changed file%s recorded for the referee" % (subject, tip[:7], len(files), "" if len(files) == 1 else "s"))


def reword(args):
    """Record the wording the comment shows for a line of done, when the line in a locked intent.md has text that can't go on a PR."""
    refuse_secret(args.to, "--as")
    found = private_lines(args.to, trace_sessions(), my_name())
    if found:
        sys.exit("--as still has text that doesn't go on a PR: %s" % found[0][:200])
    path = evidence_path(args.branch)
    done = lines_of_done(os.path.dirname(path))
    if done is not None and " ".join(args.check.split()) not in done:
        sys.exit("--check isn't a line under ## Done in this branch's intent.md")
    triples = [(RDF_TYPE, iri(EV + "Reword")), (EV + "rewords", literal(args.check)), (EV + "as", literal(args.to)),
               (PROV + "startedAtTime", literal(timestamp(), XSD_DATETIME))]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    append(path, EV + "reword:" + uuid.uuid4().hex[:12], triples)
    print("the comment will show that line as: %s" % args.to)


def retire(args):
    """Record that earlier runs no longer count, such as runs of a renamed job. They stay in evidence.nt for the referee."""
    refuse_secret(args.why, "--why")
    if not args.check and not args.before:
        sys.exit("retire takes --check, --before, or both")
    path = evidence_path(args.branch)
    runs, _ = split(load(path) if os.path.exists(path) else {})
    chosen = []
    for subject, run in runs.items():
        check, job = check_and_job(run)
        if args.check and (" ".join(check.split()), job) != (" ".join(args.check.split()), args.job or ""):
            continue
        if args.before and not one(run, PROV + "startedAtTime") < args.before:
            continue
        chosen.append(subject)
    if not chosen:
        sys.exit("no run matches")
    triples = [(RDF_TYPE, iri(EV + "Retire")), (EV + "why", literal(args.why)), (PROV + "startedAtTime", literal(timestamp(), XSD_DATETIME))]
    triples += [(EV + "retires", "<%s>" % subject) for subject in chosen]
    append(path, EV + "retire:" + uuid.uuid4().hex[:12], triples)
    print("retired %d run%s; they stay in %s for the referee" % (len(chosen), "" if len(chosen) == 1 else "s", path))


# What a fail traces to, and how its group in the reply on the PR opens.
CAUSES = {"main": "Already fails on main", "varies": "Changes from run to run", "stack": "Caused by this", "not-traced": "Not traced"}
OPENER = template("branch/fails.md").splitlines()[0]
QUOTE_HEAD = fill(template("pr/fails-comment.md"), rows="-", text="", results_url="").splitlines()[0]
NO_FAILS = fill(template("pr/fails-comment.md"), rows="", text="", results_url="\0").split("\0")[0]
REPLY_OPENINGS = (QUOTE_HEAD, NO_FAILS)

# Words that pass a verdict on a fail. The reply says where a fail comes from, and the user decides whether to accept it.
VERDICT = re.compile(
    r"(?i)\b(?:harmless|benign|breaking|acceptable|unacceptable|negligible|fine(?!-)|recommend\w*|safe to|not a (?:problem|concern)"
    r"|no concern|nothing to worry|(?:can|could|should) be (?:accepted|rejected|ignored))\b")


def diff_stat(base, commit):
    """The files that differ between main and a run's commit, as git prints them under the command that was run. "" when git can't say."""
    if not base:
        found = subprocess.run(["git", "symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD"], capture_output=True, text=True).stdout.strip()
        for name in [found] if found else ["main", "master"]:
            base = subprocess.run(["git", "merge-base", name, commit], capture_output=True, text=True).stdout.strip() or base
    if not base:
        return ""
    command = ["git", "diff", "--stat=250,200", base, commit]
    done = subprocess.run(command, capture_output=True, text=True)
    return "$ %s\n%s" % (" ".join(command), done.stdout or "(no output)\n") if done.returncode == 0 else ""


def cause(args):
    """Record what a failed run traces to, with the output that shows it. The run stays a fail."""
    refuse_secret(args.why, "--why")
    check_outputs(args.output)
    if args.cause != "not-traced" and not args.output:
        sys.exit("--cause %s needs the output that shows it, as --output FILE. Without one the fail is not-traced." % args.cause)
    path = evidence_path(args.branch)
    latest, _ = latest_runs(path)
    if (args.check, args.job or "") not in latest:
        sys.exit("no run recorded for that check%s" % (" and job" if args.job else ""))
    subject, run = latest[(args.check, args.job or "")]
    if one(run, EV + "result") != "fail":
        sys.exit("the latest run of that check is %s, not fail" % one(run, EV + "result"))
    stat = diff_stat(args.base, commit_of(run))
    if not stat and args.base:
        sys.exit("git can't diff %s and the run's commit, %s" % (args.base, commit_of(run)[:7]))
    name = EV + "cause:" + uuid.uuid4().hex[:12]
    triples = [(RDF_TYPE, iri(EV + "Cause")), (EV + "explains", "<%s>" % subject), (EV + "cause", literal(args.cause)),
               (EV + "why", literal(args.why)), (PROV + "startedAtTime", literal(timestamp(), XSD_DATETIME))]
    triples += [(EV + "output", saved_as) for saved_as in save_outputs(args.output, os.path.dirname(path), name)]
    if stat:
        with tempfile.TemporaryDirectory() as folder:
            listed = os.path.join(folder, "diff-stat.txt")
            with open(listed, "w") as handle:
                handle.write(stat)
            triples += [(EV + "output", saved_as) for saved_as in save_outputs([listed], os.path.dirname(path), name)]
    else:
        print("no diff against main was saved: git has no main branch to compare with, or not the run's commit. Pass --base.")
    append(path, name, triples)
    print("recorded %s for %s; the run stays a fail" % (args.cause, subject))
    if args.cause == "stack":
        check, job = check_and_job(run)
        print(trip_line(check, job, trips(path).get((check, job), 0)))


def cause_of(subject, run, records):
    """The latest cause recorded for a failed run, or for an earlier record of the same run, such as one made again when the user accepts the fail."""
    found = ""
    for record in sorted((r for r in records.values() if EV + "explains" in r), key=lambda r: one(r, PROV + "startedAtTime")):
        target = one(record, EV + "explains")
        other = records.get(target, {})
        same = check_and_job(other) == check_and_job(run) and one(other, EV + "why") == one(run, EV + "why") and commit_of(other) == commit_of(run)
        if target == subject or same:
            found = one(record, EV + "cause")
    return found


MAX_TRIPS = 3


def trips(path):
    """{(check, job): n}, how many times each fail went back to Build: the commits whose run of it failed with a cause of stack."""
    records = load(path) if os.path.exists(path) else {}
    found = {}
    for subject, run in records.items():
        if EV + "proves" in run and one(run, EV + "result") == "fail" and cause_of(subject, run, records) == "stack":
            found.setdefault(check_and_job(run), set()).add(commit_of(run))
    return {key: len(commits) for key, commits in found.items()}


def trip_line(check, job, n):
    name = "%s%s" % (check, " [%s]" % job if job else "")
    if n > MAX_TRIPS:
        return "stop    %s: failed with a cause of stack on %d commits, after %d trips back to Build. Don't send it back again. Ask the user with ACTION NEEDED." % (name, n, MAX_TRIPS)
    return "build   %s: trip %d of %d back to Build" % (name, n, MAX_TRIPS)


def show_trips(args):
    """Print, for each fail traced to the stack, which trip back to Build fixing it would be, or that the cap is reached."""
    path = evidence_path(args.branch)
    counts = trips(path)
    latest, _ = latest_runs(path)
    shown = False
    for (check, job), (_, run) in latest.items():
        n = counts.get((check, job), 0)
        if one(run, EV + "result") == "fail" and n:
            print(trip_line(check, job, n))
            shown = True
    if not shown:
        print("no fail is traced to the stack")


def fail_rows(path):
    """(name, why, cause) for each fail the results comment shows, in its order. The cause is "" when none is recorded."""
    records = load(path) if os.path.exists(path) else {}
    runs, _ = split(records)
    shown_as = rewordings(records)
    subject_of = {id(run): subject for subject, run in runs.items()}
    latest = published(path, runs)[0]
    order = list(dict.fromkeys(check for check, _ in latest))
    return [(cell(job or shown_as.get(" ".join(check.split()), check)), cell(one(run, EV + "why")), cause_of(subject_of[id(run)], run, records))
            for (check, job), run in sorted(latest.items(), key=lambda item: order.index(item[0][0])) if one(run, EV + "result") == "fail"]


def fails_comment(rows, text, results_url=""):
    """The reply on the fails, from templates/pr/fails-comment.md."""
    lines = "\n".join("> | %s | %s | %s |" % (name, why, MARKS["fail"]) for name, why, _ in rows)
    return fill(template("pr/fails-comment.md"), rows=lines, text=text, results_url=results_url)


def quote(rows):
    """The fail rows as a quoted table, word for word as the results comment has them."""
    return fails_comment(rows, "").rstrip("\n")


def reply_problems(text, rows, results):
    """Why the reply can't go out: a fail with no cause, a group that doesn't match the causes, a verdict, or rows the results comment doesn't have."""
    problems = ["no cause is recorded for %s" % name for name, _, found in rows if not found]
    if not text.startswith(OPENER):
        problems.append('the text opens with "%s"' % OPENER)
    groups = re.findall(r"(?m)^\*\*(.+?):\*\*[ \t]*(.*)", text)
    for key, label in CAUSES.items():
        found = [rest for head, rest in groups if head.startswith(label)]
        traced = any(row[2] == key for row in rows)
        if traced and not found:
            problems.append("a fail is recorded as %s and the text has no **%s ...:** group" % (key, label))
        elif key == "stack" and not traced and not any(rest.lower().startswith("none") for rest in found):
            problems.append('no fail is recorded as stack, so the **%s ...:** group says "none of these"' % label)
        elif key != "stack" and found and not traced:
            problems.append("the text has a **%s** group and no fail is recorded as %s" % (label, key))
    problems += ["the text passes a verdict (%s), and that's the user's to make" % word for word in sorted({m.lower() for m in VERDICT.findall(text)})]
    live = [line for line in (results or {"body": ""})["body"].splitlines() if line.rstrip().endswith("| %s |" % MARKS["fail"])]
    if len(live) != len(rows) or not all(any("| %s | " % why in line for line in live) for _, why, _ in rows):
        problems.append("the results comment on the PR doesn't have these fail rows. Run `comment` first")
    return problems


def fails(args):
    """Write the reply that says where each fail comes from, and print the call that posts it. The results comment and its counts don't change."""
    pr = pr_number(args)
    login = my_login()
    comments = comments_on(pr["number"])
    results, reply = find_comment(comments, login), find_comment(comments, login, REPLY_OPENINGS)
    rows = fail_rows(evidence_path(pr["branch"]))
    problems = []
    if rows:
        if not args.text:
            sys.exit("--text FILE is needed: %d fail%s to explain" % (len(rows), "" if len(rows) == 1 else "s"))
        with open(args.text) as handle:
            text = handle.read().strip()
        body = fails_comment(rows, text)
        problems = reply_problems(text, rows, results)
    elif not reply:
        print("no fails on #%s, so there's nothing to post" % pr["number"])
        return
    else:
        if not results or "| %s |" % MARKS["fail"] in results["body"]:
            problems = ["the results comment on the PR still has a fail row, or is missing. Run `comment` first"]
        body = fails_comment([], "", (results or {}).get("html_url") or "#")
    if args.dry_run:
        print(body, end="")
    refuse_private(body, "The reply on the fails")
    if problems:
        sys.exit("Not sent:\n" + "\n".join("  " + problem for problem in problems))
    if args.dry_run:
        return
    refuse_unless_mine(pr, login)
    send_comment(pr, "fails-comment.md", body, reply)


def head_of(branch=None):
    """The commit at the tip of the branch, or "" when git doesn't know the branch."""
    found = subprocess.run(["git", "rev-parse", "--verify", "-q", branch or "HEAD"], capture_output=True, text=True)
    return found.stdout.strip()


# The harness's own vocabulary, and who decides what. The comment is for reviewers and has evidence about the code only.
PROCESS = re.compile(
    r"(?i)\b(?:intent|eval|build)\.md\b|\b(?:evidence|trace)\.nt\b|\blines? of done\b|\bE\d+\b(?: \(|:)|\bbreak-it\b"
    r"|\bis a draft\b|\bTesting section\b")


def my_name():
    """The user's first name from git, so text that names them is caught."""
    name = subprocess.run(["git", "config", "user.name"], capture_output=True, text=True).stdout.split()
    return name[0] if name else ""


def trace_sessions():
    """The session IDs in the repo's trace.nt."""
    trace = os.path.join(outputs(), TRACE)
    return set(re.findall(r"<urn:ev:session:([^>]+)>", open(trace).read())) if os.path.exists(trace) else set()


def private_lines(text, sessions=(), me=""):
    """The lines of `text` that name Claude, a model, a session, an agent, a local path, the loop's own files and terms, or the user."""
    mine = re.compile(r"\b%s\b" % re.escape(me)) if me else None
    return [line for line in text.splitlines()
            if PRIVATE.search(line) or PROCESS.search(line) or any(s in line for s in sessions) or (mine and mine.search(line))]


def refuse_private(text, what):
    """Stop before sending text to GitHub that has something of Claude's or a local path in it."""
    refuse_secret(text, what)
    found = private_lines(text, trace_sessions(), my_name())
    if found:
        shown = "\n".join("  " + line[:200] for line in found)
        sys.exit("Not sent. %s has text that doesn't go on a PR: Claude, a model, a session, an agent, a local path,\n"
                 "or the loop's own terms (intent.md, eval.md, a line of done, an E1: label, who decides what):\n%s\n"
                 "It comes from what was recorded or passed in. Record the run again with other wording, or change the note or summary.\n"
                 "When the text is a line from a locked intent.md: give it a public wording with `reword --check ... --as ...`,\n"
                 "or record a line about the PR itself with `record --kind process` so it leaves the comment." % (what, shown))


def render(args):
    print(render_comment(evidence_path(args.branch), args.note, head_of(args.branch)), end="")


def pr_number(args):
    """The PR's number, body, branch, author, owner, and repo. With --branch and no --pr, it's that branch's PR, not the checked-out branch's."""
    number, branch = args.pr, args.branch or current_branch()
    if not number:
        found = {}
        for path in glob.glob(os.path.join(glob.escape(outputs()), "github", "*", "*-get-1.json")):
            with open(path) as handle:
                seen = json.load(handle)["reply"]
            if seen["head"]["ref"] == branch and seen["state"] == "open":
                found[seen["number"]] = path
        if not found:
            sys.exit("No open PR of %s has been read. Read it with the GitHub MCP tool pull_request_read, with method get, then run this again." % branch)
        number = max(found)
    seen, source = saved(number, "get", FRESH)
    if args.branch and args.branch != seen["head"]["ref"]:
        sys.exit("Not sent. #%s is the PR of %s, and --branch names %s. A branch's results go on its own PR." % (number, seen["head"]["ref"], args.branch))
    return {"number": number, "body": seen.get("body") or "", "branch": seen["head"]["ref"], "author": seen.get("user"),
            "owner": source["owner"], "repo": source["repo"]}


def refuse_unless_mine(pr, login):
    """Stop before writing to a PR someone else opened. The results comment and the Testing section go on the user's own PRs only."""
    author = (pr.get("author") or {}).get("login", "")
    if author != login:
        sys.exit("#%s was opened by %s, not %s. This script only writes to your own PRs." % (pr["number"], author or "someone else", login))


def comment(args):
    """Write the PR's results comment from the branch's evidence, and print the call that creates it or edits it in place."""
    pr = pr_number(args)
    if args.dry_run:
        body = render_comment(evidence_path(pr["branch"]), args.note, head_of(pr["branch"]))
        print(body, end="")
        return refuse_private(body, "The results comment")
    login = my_login()
    refuse_unless_mine(pr, login)
    comments = comments_on(pr["number"])
    posted = find_comment(comments, login)
    body = render_comment(evidence_path(pr["branch"]), args.note, head_of(pr["branch"]), posted["body"] if posted else "")
    refuse_private(body, "The results comment")
    waiting = [line[6:] for line in body.splitlines() if line.startswith("- [ ] ")]
    if waiting:
        print("Not signed off yet, for the user to tick on the PR:\n%s" % "\n".join("  " + line for line in waiting))
    reply, rows = find_comment(comments, login, REPLY_OPENINGS), fail_rows(evidence_path(pr["branch"]))
    if reply and not reply["body"].replace("\r\n", "\n").startswith(quote(rows) + "\n\n" if rows else NO_FAILS):
        print("The reply on the fails no longer matches the fail rows: %s\nTrace the new rows and update it with `fails`." % reply["html_url"])
    send_comment(pr, "results-comment.md", body, posted)


def testing(args):
    """Write the PR description with its Testing section, and print the call that updates the PR."""
    pr = pr_number(args)
    refuse_private(render_testing(args.summary, ""), "The Testing section")
    if args.dry_run:
        print(merge_testing(pr["body"], render_testing(args.summary, "<link to the results comment>")), end="")
        return
    login = my_login()
    refuse_unless_mine(pr, login)
    results = find_comment(comments_on(pr["number"]), login)
    if not results:
        sys.exit("#%s has no results comment to link. Post it with `comment` first, and read the comments again." % pr["number"])
    write_post(pr, "description.md", merge_testing(pr["body"], render_testing(args.summary, results["html_url"])), "update_pull_request", pullNumber=pr["number"])


def stack_of(branch):
    """The stack.md that lists a branch, the latest when there are several, and the branches in it from the bottom up."""
    found = [path for path in glob.glob(os.path.join(glob.escape(outputs()), "stacks", "**", "stack.md"), recursive=True) if branch in stack_branches(path)]
    path = max(found, key=os.path.getmtime) if found else None
    return path, stack_branches(path) if path else []


def progress(branch, below):
    """One line on a branch of a stack: its head, its latest results, the runs a later commit made stale, and whether it has the branch below."""
    head = head_of(branch)
    if not head:
        return "not created yet"
    path = evidence_path(branch)
    latest, carries = latest_runs(path)
    results = [one(run, EV + "result") for _, run in latest.values()]
    old = sum(standing(subject, run, carries, against(run, head))[0] in ("changed", "unknown") for subject, run in latest.values())
    said = ["at %s" % head[:7]]
    said.append(", ".join("%d %s" % (results.count(name), name) for name in ("pass", "fail", "running") if name in results)
                or ("no checks run" if os.path.exists(os.path.join(os.path.dirname(path), "build.md")) else "build not started"))
    if old:
        said.append("%d stale" % old)
    if below and head_of(below) and subprocess.run(["git", "merge-base", "--is-ancestor", below, branch], capture_output=True).returncode != 0:
        said.append("doesn't have the latest `%s`, so it needs a sync" % below)
    return ", ".join(said)


def show_stack(args):
    """Print the stack a branch is in: the path of its stack.md, each branch's progress, and the notes the branches left each other."""
    branch = args.branch or current_branch()
    path, branches = stack_of(branch)
    if not path:
        print("no stack.md lists %s. For a new stack, write %s" % (branch, os.path.join(outputs(), "stacks", branch, "stack.md")))
        return
    print("%s\n" % path)
    for below, name in zip([None, *branches[:-1]], branches, strict=True):
        print("%s `%s`: %s" % (">" if name == branch else "-", name, progress(name, below)))
    notes = os.path.join(os.path.dirname(path), "notes.md")
    if os.path.exists(notes):
        with open(notes) as handle:
            print("\nNotes:\n\n" + handle.read(), end="")


def leave_note(args):
    """Add a line to the stack's notes.md, for the other branches to read."""
    refuse_secret(args.text, "--text")
    branch = args.branch or current_branch()
    path, _ = stack_of(branch)
    if not path:
        sys.exit("no stack.md lists %s, so there's no other branch to tell" % branch)
    line = fill(template("stack/notes.md"), time=timestamp(), branch=branch, text=" ".join(args.text.split()))
    with open(os.path.join(os.path.dirname(path), "notes.md"), "a") as handle:
        handle.write(line)
    print("noted: " + line, end="")


def folder(args):
    print(os.path.dirname(evidence_path(args.branch)))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)

    o = sub.add_parser("folder", help="print the branch's folder, where its intent.md, eval.md, build.md, and evidence.nt are")
    o.add_argument("--branch", help="branch whose folder to print (default: the one checked out)")
    o.set_defaults(func=folder)

    b = sub.add_parser("stack", help="print the stack a branch is in: its stack.md, each branch's progress, and the notes they left each other")
    b.add_argument("--branch", help="a branch in the stack (default: the one checked out)")
    b.set_defaults(func=show_stack)

    n = sub.add_parser("note", help="tell the other branches in the stack about a change that affects them")
    n.add_argument("--text", required=True, help="what changed, by name, and which branch it affects")
    n.add_argument("--branch", help="the branch the change is on (default: the one checked out)")
    n.set_defaults(func=leave_note)

    r = sub.add_parser("record", help="append one check run to the branch's evidence.nt")
    r.add_argument("--check", required=True, help="the line of done from intent.md this run proves")
    r.add_argument("--why", required=True, help="what the run showed, such as a count or the error")
    r.add_argument("--result", required=True, choices=["pass", "fail", "running"])
    r.add_argument("--job", help="the job or test this run is, when several prove one line of done; each job keeps its own row")
    r.add_argument("--kind", choices=["code", "process"], default="code",
                   help="process is for a line about how the work is run, such as the PR being a draft; it is recorded and judged, and left out of the comment")
    r.add_argument("--private-note", help="a note for the user and the referee that stays out of the comment")
    r.add_argument("--metric", action="append", default=[], metavar="NAME=VALUE[,...]",
                   help="a number the run produced, one per dimension: name=value, then any of baseline=B, lower or higher (which is better), "
                        "within=T (allowed distance from the baseline), min=X, max=X, or decide (no bound, reported for the user's decision)")
    r.add_argument("--covers", nargs="*", default=[],
                   help="the paths the run loads: its packages, the lock file, the image inputs, the job's config; a later change outside them leaves the run standing")
    r.add_argument("--output", action="append", default=[], metavar="FILE",
                   help="a saved output of the run, such as a comparison's counts or digests; copied into the branch's folder for the referee, and not published")
    r.add_argument("--script", action="append", default=[], metavar="FILE",
                   help="a script or query written for this check, such as the one that compares the job's tables with the baseline's; "
                        "copied into the branch's folder for the referee, and shown in the comment's collapsed block")
    r.add_argument("--how", choices=list(HOW),
                   help="what decided the result: test (a test in the repo), ci (the PR's own checks), script (one written for this check), "
                        "search (a grep or other search of the code), job (a dev job's own result), or judge (a model read the output and decided)")
    r.add_argument("--test", action="append", default=[], metavar="NAME",
                   help="the test, CI check, or search pattern by name, such as tests/test_loader.py::test_no_schema_loads_every_row; one per name")
    r.add_argument("--exercises", metavar="TEXT", help="what the test or script runs and compares, in a few words, such as: loads a fixture feed with no schema")
    r.add_argument("--started-at", metavar="TIME", help="when the run started, in UTC such as 2026-12-14T18:03:00Z, when recording it afterwards (default: now)")
    r.add_argument("--ci-pr", type=int, metavar="PR",
                   help="for a CI check: read this PR's checks from what the GitHub MCP returned, refuse pass unless all finished and none failed, and use the PR's head commit")
    r.add_argument("--command", help="the command that was run")
    r.add_argument("--url", help="link to the run")
    r.add_argument("--ref", action="append", default=[], metavar="LABEL=URL",
                   help="link to where the record already is, such as mlflow=<run url> or lineage=<url>")
    r.add_argument("--reads", nargs="*", default=[], help="tables or paths the run reads")
    r.add_argument("--writes", nargs="*", default=[], help="tables or paths the run writes")
    r.add_argument("--ran-from-pr", type=int, help="the top-of-stack PR the jobs ran from")
    r.add_argument("--commit", help="commit the run used (default: HEAD)")
    r.add_argument("--branch", help="branch the check belongs to (default: the one checked out)")
    r.set_defaults(func=record)

    t = sub.add_parser("stale", help="print whether each check's latest run still holds at the branch's head")
    t.add_argument("--branch", help="branch to check (default: the one checked out)")
    t.set_defaults(func=stale)

    k = sub.add_parser("carry", help="record that a run on an earlier commit still holds at the head, for the referee to judge")
    k.add_argument("--check", help="the line of done, as recorded")
    k.add_argument("--all-changed", action="store_true", help="carry every run that stale prints as changed or unknown, with the one reason")
    k.add_argument("--job", help="the job, when the line has several")
    swap = k.add_mutually_exclusive_group()
    swap.add_argument("--replace", action="store_true", help="take back the run's carries and record this reason for every change since the run")
    swap.add_argument("--withdraw", action="store_true", help="take back the run's carries, such as one the referee rejected; --why says what was wrong")
    k.add_argument("--why", required=True, help="one sentence on why the changed files don't change what the run showed")
    k.add_argument("--branch", help="branch the run belongs to (default: the one checked out)")
    k.set_defaults(func=carry)

    x = sub.add_parser("retire", help="record that earlier runs no longer count, such as runs of a renamed job; they stay in evidence.nt")
    x.add_argument("--check", help="the line of done, as recorded; with no --job, its runs that have no job")
    x.add_argument("--job", help="the job whose runs to retire")
    x.add_argument("--before", metavar="TIME", help="retire runs started before this UTC time, such as 2026-12-14T18:00:00Z")
    x.add_argument("--why", required=True, help="one sentence on why the runs no longer count")
    x.add_argument("--branch", help="branch the runs belong to (default: the one checked out)")
    x.set_defaults(func=retire)

    note = "a sentence or two to open the results comment with"
    w = sub.add_parser("reword", help="set the wording the comment shows for a line of done whose text in a locked intent.md can't go on a PR")
    w.add_argument("--check", required=True, help="the line of done, as written in intent.md")
    w.add_argument("--as", dest="to", required=True, help="the same claim, worded for a reviewer")
    w.add_argument("--branch", help="branch the line belongs to (default: the one checked out)")
    w.set_defaults(func=reword)

    z = sub.add_parser("cause", help="record what a failed run traces to, for the referee and the reply on the PR; the run stays a fail")
    z.add_argument("--check", required=True, help="the line of done, as recorded")
    z.add_argument("--job", help="the job, when the line has several")
    z.add_argument("--cause", required=True, choices=list(CAUSES), help="already fails on main, varies from run to run without the change, caused by this stack or PR, or not traced")
    z.add_argument("--why", required=True, help="what was compared and what it showed, for the referee; not published")
    z.add_argument("--output", action="append", default=[], metavar="FILE", help="the raw output that shows it; needed for every cause but not-traced")
    z.add_argument("--base", metavar="COMMIT", help="the commit of main that was compared with; its diff --stat against the run's commit is saved (default: where the run's commit left main)")
    z.add_argument("--branch", help="branch the run belongs to (default: the one checked out)")
    z.set_defaults(func=cause)

    y = sub.add_parser("fails", help="write the reply that says where each fail comes from, and print the call that posts it or edits it in place")
    y.add_argument("--text", metavar="FILE", help="the text that goes under the quoted fail rows")
    y.add_argument("--pr", type=int, help="PR number (default: the current branch's PR)")
    y.add_argument("--branch", help="branch whose fails to explain, on that branch's own PR (default: the PR's branch)")
    y.add_argument("--dry-run", action="store_true", help="print the reply, and anything that stops it, without writing it")
    y.set_defaults(func=fails)

    q = sub.add_parser("trips", help="print which trip back to Build each fail traced to the stack is on, and stop after %d" % MAX_TRIPS)
    q.add_argument("--branch", help="branch whose fails to count (default: the one checked out)")
    q.set_defaults(func=show_trips)

    v = sub.add_parser("render", help="print the results comment built from evidence.nt")
    v.add_argument("--note", default="", help=note)
    v.add_argument("--branch", help="branch whose evidence to print (default: the one checked out)")
    v.set_defaults(func=render)

    c = sub.add_parser("comment", help="write the PR's results comment, and print the call that creates it or edits it in place")
    c.add_argument("--pr", type=int, help="PR number (default: the current branch's PR)")
    c.add_argument("--note", default="", help=note)
    c.add_argument("--branch", help="branch whose results to post, on that branch's own PR (default: the PR's branch)")
    c.add_argument("--dry-run", action="store_true", help="print the comment without writing it")
    c.set_defaults(func=comment)

    p = sub.add_parser("testing", help="write the PR description with its short Testing section, and print the call that updates the PR")
    p.add_argument("--summary", required=True, help="the few sentences for the Testing section: the tests and jobs, what each shows, and where they run, with no status")
    p.add_argument("--pr", type=int, help="PR number (default: the current branch's PR)")
    p.add_argument("--branch", help="branch whose results to link, on that branch's own PR (default: the one checked out)")
    p.add_argument("--dry-run", action="store_true", help="print the new description without writing it")
    p.set_defaults(func=testing)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
