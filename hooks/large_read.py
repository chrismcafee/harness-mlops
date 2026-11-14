#!/usr/bin/env python3
"""Deny a full read of a large file in the main session and the builder agent.

A coding agent spends most of its tokens on reading. This hook sends a whole-file
read of a big file to the scout agent, which runs on a cheaper model. A Read with
an offset or a limit goes through. So does `cat` piped into another command, such
as grep or head. A `cat` whose output comes straight back is treated as a full read.

A Read, Grep, or Glob inside the repo's outputs folder or the user's config folder that isn't
denied is approved for every agent, since both folders are outside the working directory.
"""
import json
import os
import re
import shlex
import sys

try:
    from trace import in_config, in_outputs, record_decision  # hooks/trace.py, next to this file
except Exception:  # a broken trace must never stop a deny
    def record_decision(call, decision, reason):
        pass

    def in_outputs(path, cwd):
        return False

    def in_config(path, cwd):
        return False

LIMIT = 350
WHOLE = {"intent.md", "eval.md", "build.md", "evidence.nt", "CLAUDE.md", "SKILL.md"}
CHAINS = re.compile(r"\n|;|&&|\|\|")


def too_long(path, cwd):
    """The file's line count if a full read of it should be denied, or 0."""
    real = os.path.realpath(os.path.join(cwd, os.path.expanduser(path)))
    home_claude = os.path.realpath(os.path.expanduser("~/.claude"))
    plugin = os.path.realpath(os.environ.get("CLAUDE_PLUGIN_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if os.path.basename(real) in WHOLE or real.startswith((home_claude + os.sep, plugin + os.sep)):
        return 0
    try:
        with open(real, "rb") as handle:
            head = handle.read(4096)
            if b"\0" in head:
                return 0
            lines = head.count(b"\n") + sum(chunk.count(b"\n") for chunk in iter(lambda: handle.read(1 << 16), b""))
    except OSError:
        return 0
    return lines if lines > LIMIT else 0


def catted(command):
    """The files a command prints whole with cat, as the last stage of a pipeline."""
    files = []
    for chain in CHAINS.split(command):
        last = chain.split("|")[-1]
        try:
            words = shlex.split(last)
        except ValueError:
            continue
        if words and os.path.basename(words[0]) == "cat" and not any(w in (">", ">>") or w.startswith(">") for w in words):
            files += [w for w in words[1:] if not w.startswith("-")]
    return files


def main():
    call = json.load(sys.stdin)
    args, tool, cwd = call.get("tool_input") or {}, call.get("tool_name"), call.get("cwd") or os.getcwd()
    limited = not (call.get("agent_id") or call.get("agent_type")) or call.get("agent_type") == "harness-mlops:builder"
    paths = []
    if tool == "Read" and not (args.get("offset") or args.get("limit") or args.get("pages")):
        paths, how = [args.get("file_path") or ""], "read the part you need with offset and limit"
    elif tool == "Bash":
        paths, how = catted(args.get("command") or ""), "read the part you need with Read's offset and limit, head, or sed -n"
    for path in paths if limited else []:
        lines = too_long(path, cwd)
        if lines:
            reason = ("%s is %d lines, over the %d-line limit for a full read here. "
                      "Give the question to the harness-mlops:scout agent, or %s." % (path, lines, LIMIT, how))
            record_decision(call, "deny", reason)
            json.dump({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                              "permissionDecisionReason": reason}}, sys.stdout)
            return
    path = args.get("file_path") or args.get("path")
    if tool in ("Read", "Grep", "Glob") and (in_outputs(path, cwd) or in_config(path, cwd)):
        json.dump({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                                          "permissionDecisionReason": "harness-mlops: a loop file or one of the user's harness files."}}, sys.stdout)


try:
    main()
except (ValueError, OSError):  # unreadable input must not fail the tool call
    pass
