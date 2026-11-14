#!/usr/bin/env python3
"""PreToolUse hook: limit each harness-mlops agent to the writes its job needs.

A plugin agent ignores `hooks` in its own frontmatter, so its limits are set here, keyed on
the call's `agent_type`, such as "harness-mlops:referee". The `tools:` line in each
agent's frontmatter is the main control. This covers what that line can't: Bash, and
where Write may go.

- reviewer: Bash runs only read-only git, file readers, and reads of a stack with gh stack.
- scout, referee, reporter, triage: Bash can't commit, push, change the worktree,
  write to GitHub, Databricks, or S3, or write a file outside a temp folder. The repo's
  outputs folder doesn't count as one, wherever it is.
  harness-evidence runs only the subcommands the agent's job uses.
- triage: Write and Edit go only to fails.md in the branch's folder.
- gardener: can't mark a PR ready, merge, review, or push to the default branch.

hooks/github.py has the limits on the GitHub MCP tools.

The deny rules read the command's text, so a script that writes (python -c, a notebook,
a job) gets past them. Calls from the main session and other plugins' agents pass.
"""
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile

try:
    from trace import in_outputs, outputs_root, outputs_top, record_decision  # hooks/trace.py, next to this file
except Exception:  # a broken trace must never stop a deny
    def outputs_top():
        return None

    def record_decision(call, decision, reason):
        pass

    def outputs_root(folder):
        return None

    def in_outputs(path, cwd):
        return False

PLUGIN = "harness-mlops:"
EVIDENCE = {
    "scout": set(),
    "referee": {"folder", "stale", "render", "trips"},
    "reporter": {"comment", "folder", "render", "stale", "testing"},
    "triage": {"cause", "fails", "folder", "stale", "render", "trips"},
}
DENYLIST = set(EVIDENCE)
JOBS = {
    "scout": "read code and data",
    "referee": "judge the evidence",
    "reporter": "post the results harness-evidence writes",
    "triage": "trace fails and write fails.md in the branch's folder",
    "reviewer": "read the diff",
}

TEMP = tuple(os.path.realpath(p) for p in {tempfile.gettempdir(), "/tmp", "/var/folders"}) + ("/tmp", "/var/folders")
OUTPUTS = list(filter(None, [outputs_top()]))  # main() adds the repo's own outputs folder
DEVICES = {"/dev/null", "/dev/stdout", "/dev/stderr", "-"}
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1([^\n]*\n).*?^\s*\2\s*$", re.S | re.M)
PREFIXES = {"sudo", "env", "time", "nohup", "command", "exec", "nice"}
SEARCH = re.compile(r"/search\b|/get\b")

FILE_WRITES = {"rm", "rmdir", "unlink", "shred", "mv", "cp", "tee", "truncate", "touch", "mkdir", "dd",
               "chmod", "chown", "ln", "install", "rsync"}
GIT_WRITES = {"commit", "push", "pull", "checkout", "switch", "reset", "rebase", "merge", "cherry-pick", "revert",
              "am", "apply", "stash", "restore", "rm", "mv", "clean", "tag", "worktree", "notes", "replace",
              "update-ref", "filter-branch", "gc", "prune", "add", "init", "submodule"}
GIT_READS = {"diff", "show", "log", "status", "blame", "rev-parse", "merge-base", "ls-files", "ls-tree", "cat-file",
             "grep", "shortlog", "describe", "name-rev", "for-each-ref", "rev-list", "show-ref", "branch", "config",
             "symbolic-ref", "archive", "fetch", "remote"}
BRANCH_WRITES = {"-d", "-D", "--delete", "-m", "-M", "--move", "-c", "-C", "--copy", "-f", "--force",
                 "-u", "--set-upstream-to", "--unset-upstream", "--edit-description"}
BRANCH_LISTS = {"-l", "--list", "-a", "--all", "-r", "--remotes", "--contains", "--no-contains", "--merged",
                "--no-merged", "--points-at", "--show-current", "-v", "-vv", "--format", "--sort"}
GH_STACK_READS = {"view", "log", "ls", "list", "status", "show"}
GH_VALUES = {"-R", "--repo"}
DATABRICKS_WRITES = ("create", "update", "edit", "delete", "destroy", "purge", "run", "submit", "deploy", "cancel",
                     "reset", "repair", "start", "stop", "restart", "put", "set", "import", "upload", "mkdir", "cp",
                     "mv", "rm", "apply", "restore", "install", "uninstall", "pin", "unpin", "transfer", "trigger",
                     "approve", "reject", "transition", "rename", "log", "bind", "unbind", "generate")
DATABRICKS_VALUES = {"-p", "--profile", "-t", "--target", "-o", "--output", "--host", "--var", "--json"}
AWS_WRITES = ("put-", "delete-", "create-", "update-", "copy-", "upload-", "start-", "stop-", "terminate-", "run-",
              "invoke", "modify-", "attach-", "detach-", "tag-", "untag-", "restore-", "send-", "publish",
              "reboot-", "cancel-", "complete-", "abort-", "set-", "add-", "remove-", "register-", "deregister-",
              "import-", "enable-", "disable-", "associate-", "disassociate-", "reset-", "replace-")
AWS_VALUES = {"--profile", "--region", "--output", "--endpoint-url", "--query"}
CURL_WRITES = {"-d", "--data", "--data-raw", "--data-binary", "--data-urlencode", "-F", "--form", "-T",
               "--upload-file", "--json"}
REVIEWER_READS = {"rg", "grep", "ls", "cat", "head", "tail", "find", "wc", "sed", "sort", "uniq", "diff", "echo",
                  "printf", "pwd", "cd", "test", "[", "true", "jq", "tree", "file", "stat", "basename", "dirname",
                  "realpath", "cut", "tr", "column", "nl", "git", "gh"}


class Denied(Exception):
    pass


def decide(call, reason):
    record_decision(call, "deny", reason)
    json.dump({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}, sys.stdout)
    sys.exit(0)


def is_temp(path):
    if path in DEVICES or path.startswith("&"):
        return True
    path = re.sub(r"^\$\{?TMPDIR\}?", tempfile.gettempdir(), os.path.expanduser(path))
    if not path.startswith("/"):
        return False
    real = os.path.realpath(path)
    if any(real == o or real.startswith(o + os.sep) for o in OUTPUTS):
        return False
    return any(real == t or real.startswith(t.rstrip("/") + "/") for t in TEMP)


def positionals(words, takes_value=()):
    """The words that aren't flags or a flag's value."""
    found, skip = [], False
    for word in words:
        if skip:
            skip = False
        elif word in takes_value:
            skip = True
        elif word == "-" or not word.startswith("-"):
            found.append(word)
    return found


def split(command):
    """The command's simple commands as lists of words, and the targets of its > redirects."""
    command = HEREDOC.sub(lambda m: m.group(3), command).replace("\n", " ; ")
    lexer = shlex.shlex(command, posix=True, punctuation_chars="();<>|&`")
    lexer.whitespace_split = True
    segments, targets, current, redirect, read_in, previous = [], [], [], False, False, ""
    for token in lexer:
        if redirect:
            if not (token.isdigit() and previous.endswith("&")):
                targets.append(token)
            redirect = False
            continue
        if read_in:
            read_in = False
            continue
        if token and set(token) <= set("();<>|&`"):
            if "(" in token or ")" in token or "`" in token or ">" not in token and "<" not in token:
                segments.append(current)
                current = []
            elif ">" in token:
                redirect, previous = True, token
            else:
                read_in = True
            continue
        if token == "$":
            continue
        current.append(token)
    segments.append(current)
    return [s for s in segments if s], targets


def strip(words):
    """The command with leading assignments, wrappers like sudo, and uv run removed."""
    while words:
        head = words[0]
        if re.match(r"^\w+=", head) or head in PREFIXES:
            words = words[1:]
        elif head == "xargs":
            words = words[1:]
            while words and words[0].startswith("-"):
                words = words[1:]
        elif head in ("uv", "poetry", "pipenv") and len(words) > 1 and words[1] == "run":
            words = words[2:]
            while words and words[0].startswith("-"):
                words = words[1:]
        elif head == "uvx":
            words = words[1:]
        else:
            break
    return words


def check_evidence(agent, words):
    sub = positionals(words[1:])
    sub = sub[0] if sub else ""
    if sub not in EVIDENCE[agent]:
        allowed = ", ".join(sorted(EVIDENCE[agent])) or "nothing"
        raise Denied("harness-evidence %s isn't part of the %s's job, which runs only: %s." % (sub, agent, allowed))
    if agent == "triage" and sub == "fails" and "--dry-run" not in words:
        raise Denied("The triage agent drafts fails.md and checks it with --dry-run. The main session posts it.")


def check_git(words, reads_only):
    rest, i = words[1:], 0
    while i < len(rest) and rest[i].startswith("-"):
        i += 2 if rest[i] in ("-C", "-c") else 1
    sub, args = (rest[i], rest[i + 1:]) if i < len(rest) else ("", [])
    pos = positionals(args)
    if sub == "branch":
        if BRANCH_WRITES & set(args) or (pos and not BRANCH_LISTS & set(args)):
            raise Denied("git branch here only lists branches.")
        return
    if sub == "config":
        if any(a.startswith(("--unset", "--add", "--replace", "--rename", "--remove", "--edit")) for a in args) or len(pos) > 1:
            raise Denied("git config here only reads.")
        return
    if sub == "symbolic-ref" and len(pos) > 1:
        raise Denied("git symbolic-ref here only reads.")
    if sub == "remote" and pos and pos[0] not in ("show", "get-url", "-v"):
        raise Denied("git remote here only reads.")
    if sub in GIT_WRITES or (reads_only and sub not in GIT_READS):
        raise Denied("git %s changes the repo or the worktree." % sub)


def check_gh(words):
    """gh is only for stacks. Everything else on GitHub goes through the GitHub MCP tools, on the agent's `tools:` line."""
    pos = positionals(words[1:], GH_VALUES)
    group, op = (pos + ["", ""])[:2]
    if group != "stack":
        raise Denied("gh is only for gh stack here. Read a PR with the GitHub MCP tools.")
    if op not in GH_STACK_READS:
        raise Denied("gh stack %s changes branches or PRs." % op)


def check_databricks(words):
    pos = positionals(words[1:], DATABRICKS_VALUES)
    if pos[:1] == ["api"]:
        verb = (pos[1:2] or [""])[0].lower()
        path = (pos[2:3] or [""])[0]
        if verb in ("put", "patch", "delete") or (verb == "post" and not SEARCH.search(path)):
            raise Denied("databricks api %s writes to the workspace." % verb)
        return
    for word in pos[:3]:
        if any(word == v or word.startswith(v + "-") for v in DATABRICKS_WRITES):
            raise Denied("databricks %s changes or runs something in the workspace." % " ".join(pos[:3]))


def check_aws(words):
    pos = positionals(words[1:], AWS_VALUES)
    service, op = (pos + ["", ""])[:2]
    if service == "s3":
        if op in ("mv", "rm", "rb", "mb") or (op in ("cp", "sync") and pos[-1].startswith("s3://")):
            raise Denied("aws s3 %s writes to S3." % op)
    elif op.startswith(AWS_WRITES):
        raise Denied("aws %s %s changes something in AWS." % (service, op))


def check_curl(words):
    method = ""
    for i, word in enumerate(words):
        if word in ("-X", "--request") and i + 1 < len(words):
            method = words[i + 1].upper()
    url = " ".join(w for w in words if "://" in w)
    writes = method in ("POST", "PUT", "PATCH", "DELETE") or CURL_WRITES & set(words)
    if writes and not (method in ("", "POST") and SEARCH.search(url)):
        raise Denied("curl with a body or %s writes to a server." % (method or "data"))


def check_files(head, words):
    args = positionals(words[1:])
    if head == "sed" and not any(w.startswith(("-i", "--in-place")) for w in words[1:]):
        return
    if head == "perl" and not any(re.match(r"^-\w*i", w) for w in words[1:]):
        return
    if head == "find":
        if "-delete" in words:
            raise Denied("find -delete removes files.")
        for flag in ("-exec", "-execdir", "-ok"):
            if flag in words:
                start = words.index(flag) + 1
                end = next((i for i in range(start, len(words)) if words[i] in (";", "+")), len(words))
                check_files(os.path.basename(words[start]) if start < len(words) else "", words[start:end])
        return
    if head == "tar":
        mode = " ".join(w for w in words[1:2] + [w for w in words if w.startswith("-")])
        target = next((words[i + 1] for i, w in enumerate(words) if w in ("-C", "--directory", "-f") and i + 1 < len(words)), "")
        if re.search(r"x|--extract|c|--create", mode) and not is_temp(target):
            raise Denied("tar here extracts or creates only in a temp folder, named literally, such as /tmp/main.")
        return
    if head == "dd":
        targets = [w[3:] for w in words if w.startswith("of=")]
    elif head in ("cp", "ln", "install", "rsync"):
        targets = args[-1:]
    elif head in ("chmod", "chown"):
        targets = args[1:]
    elif head in FILE_WRITES or head in ("sed", "perl"):
        targets = args
    else:
        return
    outside = [t for t in targets if not is_temp(t)]
    if outside:
        raise Denied("%s writes to %s. Write only to a temp folder, named literally, such as /tmp/main." % (head, outside[0]))


def check_segment(agent, words):
    words = strip(words)
    if not words:
        return
    head = os.path.basename(words[0])
    if head in ("bash", "sh", "zsh") and "-c" in words:
        i = words.index("-c")
        if i + 1 < len(words):
            check_command(agent, words[i + 1])
        return
    if head == "eval":
        check_command(agent, " ".join(words[1:]))
        return
    if re.match(r"^python3?$", head) and len(words) > 1 and words[1].endswith("evidence.py"):
        head, words = "harness-evidence", words[1:]
    if agent == "reviewer" and head not in REVIEWER_READS:
        raise Denied("The reviewer runs only read-only commands: %s." % ", ".join(sorted(REVIEWER_READS)))
    if head == "harness-evidence":
        if agent == "reviewer":
            raise Denied("The reviewer doesn't run harness-evidence.")
        check_evidence(agent, words)
    elif head == "git":
        check_git(words, agent == "reviewer")
    elif head == "gh":
        check_gh(words)
    elif head == "databricks":
        check_databricks(words)
    elif head == "aws":
        check_aws(words)
    elif head == "curl":
        check_curl(words)
    else:
        check_files(head, words)


def check_command(agent, command):
    try:
        segments, targets = split(command)
    except ValueError:
        raise Denied("This command couldn't be parsed. Run it as simpler commands, one at a time.") from None
    outside = [t for t in targets if not is_temp(t)]
    if outside:
        raise Denied("This redirects output to %s. Write only to a temp folder, named literally, such as /tmp/out.txt."
                     % outside[0])
    for words in segments:
        check_segment(agent, words)


def default_branches(cwd):
    found = subprocess.run(["git", "-C", cwd, "symbolic-ref", "--short", "-q", "refs/remotes/origin/HEAD"],
                           capture_output=True, text=True).stdout.strip()
    return {found.split("/", 1)[-1]} if found else {"main", "master"}


def check_gardener(command, cwd):
    try:
        segments, _ = split(command)
    except ValueError:
        return
    for words in segments:
        words = strip(words)
        head = os.path.basename(words[0]) if words else ""
        pos = positionals(words[1:], GH_VALUES)
        if head == "gh" and pos[:1] == ["pr"] and pos[1:2] and pos[1] in ("ready", "merge", "review"):
            raise Denied("The gardener opens a draft PR and stops. The user marks it ready, reviews, and merges.")
        if head == "gh" and pos[:2] == ["stack", "merge"]:
            raise Denied("The user starts a merge.")
        if head == "gh" and pos[:2] == ["stack", "submit"] and "--open" in words:
            raise Denied("--open marks PRs ready. The gardener's PR stays a draft.")
        if head == "git" and "push" in words:
            refs = positionals(words[words.index("push") + 1:], ("-o", "--push-option", "--repo"))[1:]
            branches = default_branches(cwd)
            if not refs:
                current = subprocess.run(["git", "-C", cwd, "symbolic-ref", "--short", "-q", "HEAD"],
                                         capture_output=True, text=True).stdout.strip()
                refs = [current]
            if any(ref.lstrip("+").split(":")[-1].replace("refs/heads/", "") in branches for ref in refs):
                raise Denied("The gardener pushes only its own gardener/<date> branch, never the default branch.")


def main():
    call = json.load(sys.stdin)
    agent_type = call.get("agent_type") or ""
    if not agent_type.startswith(PLUGIN):
        return
    agent, tool = agent_type[len(PLUGIN):], call.get("tool_name")
    args, cwd = call.get("tool_input") or {}, call.get("cwd") or os.getcwd()
    OUTPUTS.extend(filter(None, [outputs_root(cwd)]))
    try:
        if tool == "Bash" and agent == "gardener":
            check_gardener(args.get("command") or "", cwd)
        elif tool == "Bash" and (agent in DENYLIST or agent == "reviewer"):
            check_command(agent, args.get("command") or "")
        elif tool in ("Write", "Edit", "NotebookEdit") and agent in DENYLIST | {"reviewer"}:
            path = args.get("file_path") or args.get("notebook_path") or ""
            if not (agent == "triage" and tool != "NotebookEdit" and os.path.basename(path) == "fails.md" and in_outputs(path, cwd)):
                raise Denied("The %s writes no files here." % agent + (" Only fails.md in the branch's folder." if agent == "triage" else ""))
    except Denied as denied:
        job = JOBS.get(agent)
        decide(call, "harness-mlops %s: %s%s If the job needs it, say so in the report instead."
               % (agent, denied, " Its job is to %s." % job if job else ""))


try:
    main()
except (ValueError, OSError):  # unreadable input must not fail the tool call
    pass
