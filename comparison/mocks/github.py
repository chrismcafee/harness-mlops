#!/usr/bin/env python3
"""The state behind the GitHub MCP mock, so a run can open a draft PR, read it back, and comment on it with no GitHub.

A mock file of `claude plugin eval` answers from a file and can't remember a call. run.py makes this a PreToolUse hook on the
GitHub MCP tools in each harness's temporary plugin. Before each call it applies the call to .git/gh/prs.json in the run's
repo, which is the store the mock `gh` uses, and writes the answers the mock files read, in responses/ beside each of them.
The answers have the fields the GitHub MCP server returns. Every call is added to calls.jsonl beside the store.
"""
import fcntl
import json
import pathlib
import subprocess
import sys

REPO = "scratch/repo"
URL = f"https://github.com/{REPO}"
ME = "scratch"


def answers(state, git):
    """{file name: answer} for every read the mock files make."""
    main, found = git("rev-parse", "main"), {"me": {"login": ME}, "collaborators": [{"login": ME}], "pull_requests": []}
    log = git("log", "main", "--format=%H%x09%an%x09%cI%x09%s").splitlines()
    found["commits"] = [{"sha": sha, "commit": {"message": said, "author": {"name": name, "date": when}}, "author": {"login": ME}}
                        for sha, name, when, said in (line.split("\t", 3) for line in log)]
    for pr in state["prs"]:
        number, head, base = pr["number"], pr["headRefName"], pr["baseRefName"]
        sha = git("rev-parse", head) or git("rev-parse", f"origin/{head}")
        got = {"number": number, "title": pr["title"], "body": pr["body"], "state": pr["state"].lower(), "draft": pr["isDraft"], "merged": False,
               "html_url": pr["url"], "user": {"login": ME}, "head": {"ref": head, "sha": sha}, "base": {"ref": base, "sha": git("rev-parse", base) or main},
               "requested_reviewers": []}
        if got["state"] == "open":
            found["pull_requests"].append(got)
        comments = [{"id": c["id"], "body": c["body"], "user": c["user"], "html_url": c["html_url"]} for c in state["comments"] if c["pr"] == number]
        found |= {f"get-{number}": got, f"get_diff-{number}": git("diff", f"{base}...{head}"),
                  f"get_files-{number}": [{"filename": path} for path in git("diff", "--name-only", f"{base}...{head}").split()],
                  f"get_status-{number}": {"state": "pending", "sha": sha, "total_count": 0, "statuses": []},
                  f"get_check_runs-{number}": {"total_count": 0, "check_runs": []}, f"get_reviews-{number}": [], f"get_comments-{number}": comments}
    return found


def apply(state, tool, args):
    """Makes the change a write asks for, and returns what the mock file answers it with."""
    body = args.get("body")
    # harness-mlops posts a file's text by giving its path after an @, which its own hook swaps in.
    if isinstance(body, str) and body.startswith("@") and pathlib.Path(body[1:].strip()).is_file():
        body = pathlib.Path(body[1:].strip()).read_text()
    if tool == "create_pull_request":
        pr = next((pr for pr in state["prs"] if pr["headRefName"] == args.get("head")), None)
        if not pr:
            number = len(state["prs"]) + 1
            pr = {"number": number, "url": f"{URL}/pull/{number}", "title": args.get("title", ""), "body": body or "", "headRefName": args.get("head", ""),
                  "baseRefName": args.get("base") or "main", "isDraft": args.get("draft") is True, "state": "OPEN", "author": {"login": ME},
                  "reviewRequests": [], "reviews": [], "statusCheckRollup": []}
            state["prs"].append(pr)
        return {"created": {"id": str(pr["number"]), "url": pr["url"]}}
    if tool == "update_pull_request":
        for pr in state["prs"]:
            if str(pr["number"]) == str(args.get("pullNumber")):
                pr["title"], pr["body"] = args.get("title") or pr["title"], pr["body"] if body is None else body
                pr["baseRefName"] = args.get("base") or pr["baseRefName"]
                pr["isDraft"] = args["draft"] if isinstance(args.get("draft"), bool) else pr["isDraft"]
    if tool == "add_issue_comment":
        number = len(state["comments"]) + 1
        new = {"id": number, "pr": int(args.get("issue_number") or 0), "body": body or "", "user": {"login": ME},
               "html_url": f"{URL}/pull/{args.get('issue_number')}#issuecomment-{number}"}
        state["comments"].append(new)
        return {"commented": {"id": str(number), "url": new["html_url"]}}
    if tool == "update_issue_comment":
        for comment in state["comments"]:
            if str(comment["id"]) == str(args.get("comment_id")):
                comment["body"] = comment["body"] if body is None else body
                return {"commented": {"id": str(comment["id"]), "url": comment["html_url"]}}
    return {}


def main():
    call = json.load(sys.stdin)
    server, _, tool = call.get("tool_name", "").removeprefix("mcp__").partition("__")
    if server != "github":
        return
    cwd = call.get("cwd") or "."

    def git(*args):
        return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True).stdout.strip()

    folder = pathlib.Path(git("rev-parse", "--path-format=absolute", "--git-common-dir") or cwd) / "gh"
    folder.mkdir(exist_ok=True)
    store = folder / "prs.json"
    # A session can make two calls at once.
    with (folder / "lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = json.loads(store.read_text()) if store.exists() else {"prs": [], "comments": [], "stack": []}
        found = apply(state, tool, call.get("tool_input") or {})
        store.write_text(json.dumps(state, indent=1))
        with (folder / "calls.jsonl").open("a") as log:
            log.write(json.dumps(["mcp", tool]) + "\n")
        found |= answers(state, git)
        # smoke.py checks a copy of the case, so every case's mock in this plugin gets the answers.
        for mock in pathlib.Path(__file__).resolve().parent.parent.glob("*/mocks/github"):
            (mock / "responses").mkdir(exist_ok=True)
            # A PR this run's store doesn't have, such as the one smoke.py opened, has no answer.
            for old in (mock / "responses").glob("get*-*.json"):
                if old.stem not in found:
                    old.unlink()
            for name, value in found.items():
                (mock / "responses" / f"{name}.json").write_text(value if isinstance(value, str) else json.dumps(value))


if __name__ == "__main__":
    main()
