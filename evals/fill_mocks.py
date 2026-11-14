#!/usr/bin/env python3
"""Write what the GitHub MCP mock answers for each case. evals/claude-plugin-eval.sh runs it in its copy of the plugin.

`claude plugin eval` lets a mock read only files in its own folder, and the answers have the commits of the case's repo.
So this runs each case's scaffold in a temp folder and writes evals/fixtures/github/prs.json, with those commits filled in,
to the case's own mocks/github/responses/, with the fields the real server returns. A scaffold's commits have fixed dates, so
the eval has the same ones. A case that isn't built yet has no PR 42, and #43 is the one it opens.
"""
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

EVALS = pathlib.Path(__file__).resolve().parent
OURS = 42


def responses(repo, built):
    """{file name: reply} for one case's repo."""
    def git(*args):
        return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout.strip()

    head, base, branch = git("rev-parse", "HEAD"), git("rev-parse", "main"), git("branch", "--show-current")
    text = (EVALS / "fixtures" / "github" / "prs.json").read_text()
    data = json.loads(text.replace("{{head}}", head).replace("{{base}}", base))
    prs = [pr for pr in data["prs"] if built or pr["get"]["number"] != OURS]
    new = {"number": OURS + 1, "title": "", "state": "open", "draft": True, "merged": False, "html_url": f"https://github.com/scratch/repo/pull/{OURS + 1}",
           "user": {"login": data["me"]}, "head": {"ref": branch, "sha": head}, "base": {"ref": "main", "sha": base}}
    found = {"me": {"login": data["me"]}, "collaborators": [{"login": login} for login in data["collaborators"]],
             "pull_requests": [pr["get"] for pr in prs if pr["get"]["state"] == "open"]}
    log = git("log", "main", "--format=%H%x09%an%x09%cI%x09%s").splitlines()
    found["commits"] = [{"sha": sha, "commit": {"message": said, "author": {"name": name, "date": when}}, "author": {"login": "data-engineer"}}
                        for sha, name, when, said in (line.split("\t", 3) for line in log)]
    for pr in prs + ([] if built else [{"get": new, "files": [], "statuses": [], "reviews": [], "comments": []}]):
        number, sha = pr["get"]["number"], pr["get"]["head"]["sha"]
        states = {status["state"] for status in pr["statuses"]}
        state = "failure" if "failure" in states else "pending" if "pending" in states or not states else "success"
        diff = git("diff", "main...HEAD") if number == OURS else "".join(f"diff --git a/{path} b/{path}\n" for path in pr["files"])
        found |= {f"get-{number}": pr["get"], f"get_diff-{number}": diff, f"get_files-{number}": [{"filename": path} for path in pr["files"]],
                  f"get_status-{number}": {"state": state, "sha": sha, "total_count": len(pr["statuses"]), "statuses": pr["statuses"]},
                  f"get_check_runs-{number}": {"total_count": 0, "check_runs": []}, f"get_reviews-{number}": pr["reviews"],
                  f"get_comments-{number}": pr["comments"]}
    return found


def fill(case):
    scaffold = case / "scaffold.sh"
    with tempfile.TemporaryDirectory() as repo:
        # With no global git config, such as commit signing, the commits are the ones the eval makes.
        env = os.environ | {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
        subprocess.run(["bash", str(scaffold)], cwd=repo, env=env, check=True, capture_output=True)
        found = responses(repo, "\nload_mocks built\n" in scaffold.read_text())
    mocks = case / "mocks" / "github"
    shutil.rmtree(mocks, ignore_errors=True)
    shutil.copytree(EVALS / "mocks" / "github", mocks)
    (mocks / "responses").mkdir()
    for name, value in found.items():
        (mocks / "responses" / f"{name}.json").write_text(value if isinstance(value, str) else json.dumps(value))


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fill, sorted(path.parent for path in EVALS.glob("*/scaffold.sh"))))
