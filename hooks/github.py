#!/usr/bin/env python3
"""PreToolUse and PostToolUse hook for the GitHub MCP tools, whatever name the server is connected under.

Before a call:
- Asks the user before a merge, turning on auto-merge, or marking a PR ready.
- Swaps in a file's text when a body is `@` and the full path of a file in the repo's outputs folder, such as
  the results comment harness-evidence wrote, so a long comment is posted word for word.
- An agent of this plugin opens PRs only as drafts, and never closes one or marks it ready.
- The reporter posts only files harness-evidence wrote, and only on a PR the user opened.

After a call, it saves what `get_me` and `pull_request_read` returned in github/ in the outputs folder. harness-evidence
is a script and can't call an MCP tool, so it reads the PR, its comments, and its CI checks from there.
"""
import glob
import json
import os
import re
import sys
import time

try:
    from trace import in_outputs, outputs_root, record_decision  # hooks/trace.py, next to this file
except Exception:  # a broken trace must never stop an ask or a deny
    def outputs_root(folder):
        return None

    def in_outputs(path, cwd):
        return False

    def record_decision(call, decision, reason):
        pass

PLUGIN = "harness-mlops:"
MERGES = {"mergepullrequest", "enablepullrequestautomerge"}
SAVED = {"get", "get_comments", "get_check_runs", "get_status"}
WRITTEN = {"results-comment.md", "fails-comment.md", "description.md"}  # by harness-evidence, in the branch's folder
FILE = re.compile(r"^@(~?/[^\n]+)$")
MERGE_REASON = "harness-mlops: the user starts a merge. Approve it only if you asked for it."
READY_REASON = "harness-mlops: the user marks PRs ready, which requests reviewers. Approve it only if you asked for it."


def decide(call, decision, reason, changed=None):
    if decision in ("deny", "ask"):
        record_decision(call, decision, reason)
    said = {"hookEventName": "PreToolUse"}
    if decision:
        said.update(permissionDecision=decision, permissionDecisionReason=reason)
    if changed:
        said["updatedInput"] = changed
    json.dump({"hookSpecificOutput": said}, sys.stdout)
    sys.exit(0)


def folder(cwd, args):
    """Where a repo's saved replies go: github/<owner>__<repo>/ in the outputs folder. None outside a repo."""
    outputs = outputs_root(cwd)
    names = [re.sub(r"[^\w.-]", "_", str(args.get(key) or "")) for key in ("owner", "repo")]
    return os.path.join(outputs, "github", "__".join(names)) if outputs and all(names) else None


def reply(response):
    """The JSON in an MCP tool's reply, which can be a string, a list of content blocks, or an object that has them."""
    if isinstance(response, dict) and "content" in response:
        response = response["content"]
    if isinstance(response, list) and response and all(isinstance(block, dict) and "text" in block for block in response):
        response = "".join(block["text"] for block in response)
    return json.loads(response) if isinstance(response, str) else response


def read(path):
    try:
        with open(path) as handle:
            return json.load(handle)["reply"]
    except (OSError, ValueError, KeyError):
        return None


def forget(*patterns):
    for pattern in patterns:
        for path in glob.glob(pattern):
            os.unlink(path)


def after(call, tool, args, cwd):
    if tool == "get_me":
        outputs = outputs_root(cwd)
        name, where = "me.json", os.path.join(outputs, "github") if outputs else None
    else:
        where = folder(cwd, args)
        if not where:
            return
        if tool == "update_issue_comment":
            return forget(os.path.join(glob.escape(where), "*-get_comments-*.json"))
        number = args.get("pullNumber") or args.get("issue_number")
        if tool in ("add_issue_comment", "update_pull_request"):
            # The write makes the saved reply out of date, so harness-evidence asks for a new read.
            kind = "get_comments" if tool == "add_issue_comment" else "get"
            return forget(os.path.join(glob.escape(where), "%s-%s-*.json" % (number, kind)))
        if tool != "pull_request_read" or args.get("method") not in SAVED:
            return
        page = int(args.get("page") or 1)
        name = "%d-%s-%d.json" % (int(number), args["method"], page)
        if page == 1:
            forget(os.path.join(glob.escape(where), "%d-%s-*.json" % (int(number), args["method"])))
    if not where:
        return
    said = reply(call.get("tool_response"))
    if tool == "get_me":
        said = {"login": said["login"]}  # the rest of the profile, such as an email, isn't needed
    saved = {"at": time.time(), "owner": args.get("owner"), "repo": args.get("repo"), "perPage": int(args.get("perPage") or 30),
             "reply": said}
    os.makedirs(where, exist_ok=True)
    with open(os.path.join(where, name), "w") as handle:
        json.dump(saved, handle)


def refuse_unless_mine(call, tool, args, cwd):
    """The reporter writes only to the user's own PR, going by the PR it read."""
    where = folder(cwd, args) or ""
    me = (read(os.path.join(os.path.dirname(where), "me.json")) or {}).get("login")
    number = args.get("pullNumber") or args.get("issue_number")
    if tool == "update_issue_comment":
        for path in glob.glob(os.path.join(glob.escape(where), "*-get_comments-*.json")):
            for comment in read(path) or []:
                if str(comment.get("id")) == str(args.get("comment_id")) and me and (comment.get("user") or {}).get("login") == me:
                    number = os.path.basename(path).split("-")[0]
    pr = read(os.path.join(where, "%s-get-1.json" % number)) or {}
    if not me or (pr.get("user") or {}).get("login") != me:
        decide(call, "deny", "harness-mlops: the reporter writes only to a PR the user opened. Read it first with get_me, and with "
                             "pull_request_read and the methods get and get_comments. If someone else opened it, report that and stop.")


def before(call, tool, args, cwd):
    agent = call.get("agent_type") or ""
    agent = agent[len(PLUGIN):] if agent.startswith(PLUGIN) else ""
    if tool.replace("_", "").lower() in MERGES:
        decide(call, "deny" if agent else "ask", MERGE_REASON)
    if tool == "update_pull_request" and args.get("draft") is False:
        decide(call, "deny" if agent else "ask", READY_REASON)
    if agent and tool == "create_pull_request" and args.get("draft") is not True:
        decide(call, "deny", "harness-mlops: open the PR as a draft, with draft set to true. The user marks it ready.")
    if agent and tool == "update_pull_request" and args.get("state") == "closed":
        decide(call, "deny", "harness-mlops: only the user closes a PR.")

    writes = tool in ("add_issue_comment", "update_issue_comment", "update_pull_request")
    body = args.get("body")
    named = FILE.match(body.strip()) if isinstance(body, str) else None
    path = os.path.realpath(os.path.expanduser(named.group(1))) if named else ""
    if agent == "reporter" and writes:
        extra = set(args) - {"owner", "repo", "issue_number", "pullNumber", "comment_id", "body"}
        if extra or os.path.basename(path) not in WRITTEN:
            decide(call, "deny", "harness-mlops: the reporter posts only what harness-evidence wrote. Make the call it printed, "
                                 "with the body it gave and nothing added.")
        refuse_unless_mine(call, tool, args, cwd)
    if not named:
        return
    if not in_outputs(path, cwd) or not os.path.isfile(path):
        decide(call, "deny", "harness-mlops: %s isn't a file in the repo's outputs folder, so the body would be only its path." % named.group(1))
    with open(path) as handle:
        changed = dict(args, body=handle.read())
    # The reporter's file and PR are both checked above. For anyone else, the usual permission prompt shows the text.
    decide(call, "allow" if agent == "reporter" else None, "harness-mlops: the text harness-evidence wrote, on the user's own PR.", changed)


def main():
    call = json.load(sys.stdin)
    tool = (call.get("tool_name") or "").rsplit("__", 1)[-1]
    args, cwd = call.get("tool_input") or {}, call.get("cwd") or os.getcwd()
    if call.get("hook_event_name") == "PostToolUse":
        after(call, tool, args, cwd)
    else:
        before(call, tool, args, cwd)


try:
    main()
except (ValueError, OSError, TypeError, AttributeError, KeyError):  # unreadable input must not fail the tool call
    pass
