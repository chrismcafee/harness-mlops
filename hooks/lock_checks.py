#!/usr/bin/env python3
"""PreToolUse hook: stop the agent from changing a check to get a pass.

- intent.md and eval.md are locked once build.md is in the same folder.
- stack.md is locked once any branch it lists has a build.md. notes.md beside it is only added to, with harness-evidence note,
  so two worktrees never overwrite each other.
- Test files are locked once the branch has recorded evidence. Adding to one is
  allowed. Changing or removing a line, adding a skip, or removing the folder is denied.
- The user lifts the test lock by creating unlock-tests in the branch's folder.
- An Edit or Write inside the repo's outputs folder or the user's config folder that no lock
  stops is approved, since both are outside the working directory and Build runs with nobody to ask.

Bash is matched on common commands that write or delete a file, so a script or a patch can
still get past it, and so can an early return added to a test. The referee reads the diff for changed tests.
"""
import glob
import json
import os
import re
import subprocess
import sys

try:
    from trace import in_config, in_outputs, outputs_root, outputs_top, record_decision, stack_branches  # hooks/trace.py, next to this file
except Exception:  # a broken trace must never stop a deny
    def record_decision(call, decision, reason):
        pass

    def outputs_root(folder):
        return None

    def outputs_top():
        return None

    def stack_branches(path):
        return []

    def in_outputs(path, cwd):
        return False

    def in_config(path, cwd):
        return False

LOCKED = ("intent.md", "eval.md")
UNLOCK = "unlock-tests"
TEST = re.compile(r"(^|/)(tests?/|conftest\.py$|test_[^/]+\.\w+$|[^/]+_test\.\w+$|[^/]+\.(test|spec)\.\w+$)")
SKIP = re.compile(r"\b(skip|skipif|skipTest|importorskip|xfail)\b|\.(only|todo)\(")
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1(.*?\n).*?^\s*\2\s*$", re.S | re.M)
WRITES = re.compile(r"(?:^|[;&|\n]|\bxargs\s)\s*(?:sudo\s+)?(sed\s+(?:-\S+\s+)*-i|perl\s+-\S*i|rm|mv|cp|tee|truncate|touch|git\s+(?:checkout|restore|rm|mv))\b([^;&|\n]*)")
REMOVES = re.compile(r"(?:git\s+)?(?:rm|mv|checkout|restore)$")
CD = re.compile(r"(?:^|[;&|(\n]\s*)cd\s+(['\"]?)([^'\";&|\s]+)\1")
REDIRECT = re.compile(r"(?<![0-9&])>{1,2}\s*([^\s;&|>]+)")

CHECKS_REASON = (
    "intent.md, eval.md, and a stack's stack.md are locked once build.md exists. Leave the file as it is, "
    "keep building, and report the problem with the eval results."
)
NOTES_REASON = "A stack's notes.md is shared by every worktree. Add a line with: harness-evidence note --branch <branch> --text \"<text>\""
TESTS_REASON = (
    "%s is locked because this branch has recorded evidence. Fix the code, or add a new test. "
    "If the test itself is wrong, leave it, carry on with the rest, and report it with the eval results. "
    "Only the user can unlock the tests, by running: ! touch %s"
)


CALL = {}


def deny(reason):
    record_decision(CALL, "deny", reason)
    json.dump({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}, sys.stdout)
    sys.exit(0)


def git(folder, *args):
    found = subprocess.run(["git", "-C", folder, *args], capture_output=True, text=True)
    return found.stdout.strip() if found.returncode == 0 else ""


def stack_file(path):
    """Whether a path is a file in stacks/ in an outputs folder, and that outputs folder."""
    outputs, found, _ = os.path.realpath(path).rpartition(os.sep + "stacks" + os.sep)
    return outputs if found and outputs_top() and (outputs_root(os.getcwd()) == outputs or outputs.startswith(outputs_top() + os.sep)) else None


def check_locked(path):
    outputs = stack_file(path) if os.path.basename(path) in ("stack.md", "notes.md") else None
    if outputs and os.path.basename(path) == "notes.md":
        deny(NOTES_REASON)
    if outputs:
        return any(os.path.exists(os.path.join(outputs, branch, "build.md")) for branch in stack_branches(path))
    return os.path.basename(path) in LOCKED and os.path.exists(os.path.join(os.path.dirname(path), "build.md"))


def test_lock(path):
    """The unlock file's path when `path` is a locked test file, or None."""
    folder = os.path.dirname(path)
    if not os.path.exists(path) or not os.path.isdir(folder):
        return None
    root = git(folder, "rev-parse", "--show-toplevel")
    branch = git(folder, "symbolic-ref", "--short", "-q", "HEAD")
    if not (root and branch) or not TEST.search(os.path.relpath(os.path.realpath(path), os.path.realpath(root))):
        return None
    outputs = outputs_root(folder)
    if not outputs:
        return None
    outputs = os.path.join(outputs, branch)
    if not os.path.exists(os.path.join(outputs, "evidence.nt")) or os.path.exists(os.path.join(outputs, UNLOCK)):
        return None
    return os.path.join(outputs, UNLOCK)


def only_adds(old, new):
    """Whether every line of `old` is still in `new`, in order, with no new skip."""
    rest = iter(new.splitlines())
    return all(line in rest for line in old.splitlines()) and len(SKIP.findall(new)) <= len(SKIP.findall(old))


def after_edit(tool, args, old):
    if tool == "Write":
        return args.get("content") or ""
    if tool == "Edit":
        return old.replace(args.get("old_string") or "", args.get("new_string") or "", -1 if args.get("replace_all") else 1)
    return ""


def locked_inside(folder):
    """The locked files in a folder a command removes: the loop's files, and the tests when it's a test folder."""
    found = [os.path.join(folder, name) for name in LOCKED]
    if TEST.search(folder.rstrip(os.sep) + os.sep):
        found += [os.path.join(at, name) for at, _, names in os.walk(folder) for name in names]
    return found


def written(command, cwd):
    """(word, path) for each file a shell command writes or removes, with globs and a leading cd filled in."""
    words = [(m.start(), w) for m in REDIRECT.finditer(command) for w in [m.group(1)]]
    folders = []
    for m in WRITES.finditer(command):
        args = [w for w in m.group(2).split() if not w.startswith("-")]
        words += [(m.start(), w) for w in args]
        if REMOVES.match(m.group(1)):
            # mv's last word is where the files go, which is fine to add to.
            folders += [(m.start(), w) for w in (args[:-1] if m.group(1).endswith("mv") else args)]
    for start, word in words:
        base = cwd
        for move in CD.finditer(command[:start + 1]):
            base = os.path.join(base, os.path.expanduser(move.group(2)))
        path = os.path.normpath(os.path.join(base, os.path.expanduser(word.strip("'\"()"))))
        for one in glob.glob(path) or [path]:
            yield word, one
            if (start, word) in folders and os.path.isdir(one):
                yield from ((word, inside) for inside in locked_inside(one))


def guard_bash(command, cwd):
    for word, path in written(HEREDOC.sub(lambda m: m.group(3), command), cwd):
        if os.path.basename(path) == UNLOCK:
            deny("Only the user can unlock the tests.")
        if check_locked(path):
            deny(CHECKS_REASON)
        unlock = test_lock(path)
        if unlock:
            deny(TESTS_REASON % (word, unlock))


def main():
    call = json.load(sys.stdin)
    CALL.update(call)
    args, tool, cwd = call.get("tool_input") or {}, call.get("tool_name"), call.get("cwd") or os.getcwd()
    if tool == "Bash":
        return guard_bash(args.get("command") or "", cwd)
    path = os.path.join(cwd, os.path.expanduser(args.get("file_path") or args.get("notebook_path") or ""))
    if os.path.basename(path) == UNLOCK:
        deny("Only the user can unlock the tests.")
    if check_locked(path):
        deny(CHECKS_REASON)
    unlock = test_lock(path)
    if unlock:
        with open(path, encoding="utf-8", errors="replace") as handle:
            old = handle.read()
        if not only_adds(old, after_edit(tool, args, old)):
            deny(TESTS_REASON % (os.path.basename(path), unlock))
    if in_outputs(path, cwd) or in_config(path, cwd):
        json.dump({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                                          "permissionDecisionReason": "harness-mlops: a loop file or one of the user's harness files."}}, sys.stdout)


try:
    main()
except (ValueError, OSError):  # unreadable input or a missing file must not fail the tool call
    pass
