#!/usr/bin/env python3
"""Append each tool call to trace.nt in the repo's outputs folder, as N-Triples.

A call that fails (PostToolUseFailure) or that auto mode denies (PermissionDenied)
is logged with an outcome and the first line of its error or the denial reason. A call the
permission prompt refuses fires neither event, so it isn't recorded.
On Stop and SubagentStop it also records the tokens used so far, per model.
The other hooks call record_decision() to log a call they denied or asked about.
An error never blocks a tool call.

outputs_root() is the folder with a repo's loop files, outside the repo: trace.nt and a
folder for each branch. The other hooks and the eval skill's scripts import it from here.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import uuid

CONFIG_ENV = "HARNESS_MLOPS_CONFIG"  # the tests point these two at scratch folders
STATE_ENV = "HARNESS_MLOPS_STATE"
SETTING = "harness-mlops.outputs"
NAME = "trace.nt"
EV = "urn:ev:"
PROV = "http://www.w3.org/ns/prov#"
RDF_TYPE = "http://www.w3.org/1999/02/22-rdf-syntax-ns#type"
XSD_DATETIME = "http://www.w3.org/2001/XMLSchema#dateTime"
USAGE_PREDICATES = {
    "input_tokens": "inputTokens", "output_tokens": "outputTokens",
    "cache_creation_input_tokens": "cacheWriteTokens", "cache_read_input_tokens": "cacheReadTokens",
}
USAGE_KEYS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")


def iri(value):
    return "<%s>" % urllib.parse.quote(value, safe=":/.-_~@#?=&%+")


def literal(value, datatype=None):
    escaped = str(value).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r")
    return '"%s"%s' % (escaped, "^^<%s>" % datatype if datatype else "")


def worktree_root(folder):
    while True:
        if os.path.exists(os.path.join(folder, ".git")):
            return folder
        parent = os.path.dirname(folder)
        if parent == folder:
            return None
        folder = parent


def own_git_dir(root):
    """The folder with a worktree's own HEAD. A linked worktree's .git is a file that points at it."""
    entry = os.path.join(root, ".git")
    if os.path.isdir(entry):
        return entry
    try:
        pointer = open(entry).read().strip()
    except OSError:
        return None
    if not pointer.startswith("gitdir:"):
        return None
    path = pointer.split(":", 1)[1].strip()
    return path if os.path.isabs(path) else os.path.join(root, path)


def git_dir(root):
    """The repo's .git folder, which all its worktrees share."""
    path = own_git_dir(root)
    if not path:
        return None
    common = os.path.join(path, "commondir")
    if os.path.exists(common):
        path = os.path.normpath(os.path.join(path, open(common).read().strip()))
    return path


def current_branch(root):
    """The branch checked out in a worktree, or None when its HEAD is on a commit, as it is during a rebase."""
    try:
        with open(os.path.join(own_git_dir(root) or "", "HEAD")) as handle:
            head = handle.read().strip()
    except OSError:
        return None
    return head[len("ref: refs/heads/"):] if head.startswith("ref: refs/heads/") else None


def root_of(args, cwd):
    """The worktree a call is for: the one with the file it names, when that's in the same repo, or the one it ran in."""
    root = worktree_root(os.path.abspath(cwd))
    target = args.get("file_path") or args.get("notebook_path") or args.get("path")
    other = worktree_root(os.path.dirname(target)) if isinstance(target, str) and os.path.isabs(target) else None
    if root and other and other != root and os.path.realpath(git_dir(other) or "") == os.path.realpath(git_dir(root) or "-"):
        return other
    return root


def config_folder():
    """The folder with the user's own files, such as persona.md, commands.md, and learnings.md.

    It's ~/.config/harness-mlops/, outside the plugin's folder, which an update replaces, and outside
    ~/.claude, where Claude Code prompts for or denies a Write or Edit whatever a hook decides.
    """
    return os.path.realpath(os.environ.get(CONFIG_ENV) or os.path.expanduser("~/.config/harness-mlops"))


def outputs_top():
    """The folder that has every repo's outputs folder: ~/.local/state/harness-mlops/outputs/."""
    return os.path.join(os.path.realpath(os.environ.get(STATE_ENV) or os.path.expanduser("~/.local/state/harness-mlops")), "outputs")


def outputs_root(folder):
    """The outputs folder for the repo `folder` is in, or None outside a repo.

    It's the folder the repo's git config names in harness-mlops.outputs, taken from the main
    checkout when it's relative. Otherwise it's <repo key>/ in outputs_top(),
    where the key is the main checkout's folder name and 8 characters of a hash of its git
    folder's path, so every worktree of a repo has the same folder and two clones never share one.
    """
    root = worktree_root(os.path.abspath(folder))
    common = git_dir(root) if root else None
    if not common:
        return None
    common = os.path.realpath(common)
    main = os.path.dirname(common) if os.path.basename(common) == ".git" else common
    try:
        named = subprocess.run(["git", "-C", root, "config", "--get", SETTING],
                               capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        named = ""
    if named:
        return os.path.realpath(os.path.join(main, os.path.expanduser(named)))
    top = outputs_top()
    if not top:
        return None
    return os.path.join(top, "%s-%s" % (os.path.basename(main), hashlib.sha1(common.encode()).hexdigest()[:8]))


def make_outputs(outputs):
    os.makedirs(outputs, exist_ok=True)


def in_outputs(path, cwd):
    """Whether `path` is inside the outputs folder of the repo `cwd` is in."""
    outputs = outputs_root(cwd)
    if not outputs or not path:
        return False
    return os.path.realpath(os.path.join(cwd, os.path.expanduser(path))).startswith(outputs + os.sep)


def in_config(path, cwd):
    """Whether `path` is inside the folder with the user's own files."""
    if not path:
        return False
    return os.path.realpath(os.path.join(cwd, os.path.expanduser(path))).startswith(config_folder() + os.sep)


STACK_ROW = re.compile(r"^\|\s*\d+\s*\|\s*`([^`]+)`", re.M)


def stack_branches(path):
    """The branches a stack.md lists, from the bottom up."""
    try:
        with open(path) as handle:
            return STACK_ROW.findall(handle.read())
    except OSError:
        return []


def write(outputs, triples):
    make_outputs(outputs)
    with open(os.path.join(outputs, NAME), "a") as handle:
        for subject, predicate, obj in triples:
            handle.write("%s <%s> %s .\n" % (subject, predicate, obj))


def record_decision(call, decision, reason):
    """Log a tool call that a hook denied or asked about. Never raises."""
    try:
        outputs = outputs_root(call.get("cwd") or os.getcwd())
        if outputs is None:
            return
        args = call.get("tool_input") or {}
        subject = iri(EV + "decision:" + uuid.uuid4().hex[:12])
        target = args.get("file_path") or args.get("notebook_path") or (args.get("command") or "")[:200]
        branch = current_branch(root_of(args, call.get("cwd") or os.getcwd()))
        write(outputs, [
            (subject, RDF_TYPE, iri(EV + "Decision")),
            (subject, EV + "session", iri(EV + "session:" + str(call.get("session_id") or "unknown"))),
            (subject, PROV + "wasAssociatedWith", iri(EV + "agent:" + str(call.get("agent_type") or "main"))),
            (subject, PROV + "startedAtTime", literal(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), XSD_DATETIME)),
            (subject, EV + "tool", literal(call.get("tool_name") or "unknown")),
            (subject, EV + "decision", literal(decision)),
            (subject, EV + "reason", literal(reason[:300])),
            (subject, EV + "target", literal(target)),
        ] + ([(subject, EV + "branch", literal(branch))] if branch else []))
    except Exception:  # logging must never change the hook's answer
        pass


def tokens_by_model(transcript):
    """Sum the usage of each assistant message in a transcript, once per message id."""
    totals, seen = {}, set()
    with open(transcript) as handle:
        for line in handle:
            try:
                message = json.loads(line).get("message") or {}
            except ValueError:
                continue
            usage, ident = message.get("usage"), message.get("id")
            if not isinstance(usage, dict) or ident in seen:
                continue
            seen.add(ident)
            bucket = totals.setdefault(message.get("model") or "unknown", dict.fromkeys(USAGE_KEYS, 0))
            for key in USAGE_KEYS:
                bucket[key] += int(usage.get(key) or 0)
    return totals


def main():
    call = json.load(sys.stdin)
    cwd = os.path.abspath(call.get("cwd") or os.getcwd())
    root, outputs = root_of(call.get("tool_input") or {}, cwd), outputs_root(cwd)
    if outputs is None:
        return

    event = call.get("hook_event_name")
    now = literal(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), XSD_DATETIME)
    session = iri(EV + "session:" + str(call.get("session_id") or "unknown"))
    agent = iri(EV + "agent:" + str(call.get("agent_type") or "main"))
    branch = current_branch(root)
    triples = []

    if event in ("PostToolUse", "PostToolUseFailure", "PermissionDenied"):
        args = call.get("tool_input") or {}
        subject = iri(EV + "call:" + uuid.uuid4().hex[:12])
        triples += [
            (subject, RDF_TYPE, iri(PROV + "Activity")),
            (subject, EV + "session", session),
            (subject, PROV + "wasAssociatedWith", agent),
            (subject, PROV + "startedAtTime", now),
            (subject, EV + "tool", literal(call.get("tool_name") or "unknown")),
        ]
        if branch:
            triples.append((subject, EV + "branch", literal(branch)))
        if str(call.get("tool_name")).startswith("mcp__") and isinstance(args.get("method"), str):
            triples.append((subject, EV + "method", literal(args["method"])))
        if call.get("model"):
            triples.append((subject, EV + "model", literal(call["model"])))
        if call.get("duration_ms") is not None:
            triples.append((subject, EV + "ms", literal(call["duration_ms"])))
        if event != "PostToolUse":
            # Only the first line, such as "Exit code 1", so command output isn't saved to the trace.
            why = str(call.get("error") or call.get("reason") or "").strip().splitlines()
            triples.append((subject, EV + "outcome", literal("failed" if event == "PostToolUseFailure" else "denied")))
            if why:
                triples.append((subject, EV + "error", literal(why[0][:200])))
        target = (args.get("file_path") or args.get("notebook_path") or args.get("subagent_type") or args.get("skill")
                  or args.get("path"))
        if target:
            # Inside the worktree or the outputs folder, keep the path relative, so a local folder name never reaches a PR.
            if os.path.isabs(target) and os.path.abspath(target).startswith(root + os.sep):
                target = os.path.relpath(target, root)
            elif os.path.isabs(target) and os.path.realpath(target).startswith(outputs + os.sep):
                target = os.path.join("outputs", os.path.relpath(os.path.realpath(target), outputs))
            triples.append((subject, EV + "target", literal(target)))
        if call.get("tool_name") == "Read" and not (args.get("offset") or args.get("limit") or args.get("pages")):
            triples.append((subject, EV + "wholeFile", literal("true")))
    else:
        transcript = call.get("agent_transcript_path") or call.get("transcript_path")
        if not (transcript and os.path.exists(transcript)):
            return
        for model, usage in tokens_by_model(transcript).items():
            subject = iri(EV + "usage:" + uuid.uuid4().hex[:12])
            triples += [
                (subject, RDF_TYPE, iri(EV + "Usage")),
                (subject, EV + "session", session),
                (subject, PROV + "wasAssociatedWith", agent),
                (subject, PROV + "startedAtTime", now),
                (subject, EV + "model", literal(model)),
            ]
            if branch:
                triples.append((subject, EV + "branch", literal(branch)))
            triples += [(subject, EV + USAGE_PREDICATES[key], literal(usage[key])) for key in USAGE_KEYS]
    if not triples:
        return

    write(outputs, triples)


if __name__ == "__main__":
    try:
        main()
    except Exception:  # an error here must not fail the tool call
        pass
