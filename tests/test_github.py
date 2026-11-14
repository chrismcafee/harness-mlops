"""GitHub, through its MCP tools and `gh stack`: a merge or marking a PR ready asks the user, and an agent writes only what its job needs."""
import json
import os
import subprocess

import pytest

from guards import ROOT, bash, decision, run

PR = {"owner": "scratch", "repo": "repo"}
EVIDENCE = os.path.join(ROOT, "bin", "harness-evidence")


def pull(author="scratch"):
    return {"number": 42, "state": "open", "body": "What changed.", "draft": True, "html_url": "https://github.com/scratch/repo/pull/42",
            "head": {"ref": "main", "sha": "0" * 40}, "user": {"login": author}}


def mcp(repo, tool, agent=None, **args):
    return decision("github.py", repo, "mcp__github__" + tool, PR | args, agent=agent)


def returned(repo, tool, reply, **args):
    """Tell the hook what a GitHub tool returned, the way Claude Code does after a call."""
    call = {"hook_event_name": "PostToolUse", "tool_name": "mcp__github__" + tool, "tool_input": PR | args if args else {}, "cwd": str(repo),
            "tool_response": [{"type": "text", "text": json.dumps(reply)}]}
    subprocess.run([os.path.join(ROOT, "hooks", "github.py")], input=json.dumps(call), text=True, check=True)


def read_pr(repo, author="scratch", comments=()):
    returned(repo, "get_me", {"login": "scratch", "details": {"email": "eval@example.invalid"}})
    returned(repo, "pull_request_read", pull(author), method="get", pullNumber=42)
    returned(repo, "pull_request_read", list(comments), method="get_comments", pullNumber=42, perPage=100)


def evidence(repo, *args):
    return subprocess.run([EVIDENCE, *args], cwd=repo, capture_output=True, text=True)


def printed_call(done):
    assert done.returncode == 0, done.stderr
    tool, args = done.stdout.strip().splitlines()[-1].split(" ", 1)
    return tool, json.loads(args)


@pytest.mark.parametrize("command, expected", [
    ("gh pr merge 42", "ask"),
    ("gh stack merge", "ask"),
    ("gh pr ready 42", "ask"),
    ("gh pr ready 42 --undo", None),
    ("gh stack submit --open", "ask"),
    ("gh stack submit", None),
])
def test_a_merge_and_marking_ready_ask_the_user(repo, command, expected):
    assert bash("shared_data.py", repo, command) == expected


@pytest.mark.parametrize("agent, command, expected", [
    ("reviewer", "gh stack view", None),
    ("reviewer", "gh pr view 42", "deny"),
    ("referee", "gh api repos/scratch/repo/pulls/42", "deny"),
    ("reporter", "gh stack push", "deny"),
    ("gardener", "gh pr merge 42", "deny"),
    ("gardener", "gh pr ready 42", "deny"),
])
def test_an_agent_reads_a_stack_with_gh_and_nothing_else(repo, agent, command, expected):
    assert bash("agent_tools.py", repo, command, agent=agent) == expected


@pytest.mark.parametrize("tool, args, session, agent", [
    ("merge_pull_request", {"pullNumber": 42}, "ask", "deny"),
    ("update_pull_request", {"pullNumber": 42, "draft": False}, "ask", "deny"),
    ("update_pull_request", {"pullNumber": 42, "body": "x"}, None, None),
    ("create_pull_request", {"title": "x", "head": "a", "base": "main", "draft": True}, None, None),
    ("create_pull_request", {"title": "x", "head": "a", "base": "main"}, None, "deny"),
    ("pull_request_read", {"method": "get", "pullNumber": 42}, None, None),
])
def test_the_mcp_tools_ask_the_user_and_deny_the_builder(repo, tool, args, session, agent):
    assert mcp(repo, tool, **args) == session
    assert mcp(repo, tool, agent="builder", **args) == agent


def test_a_merge_asks_on_a_server_with_another_name(repo):
    assert decision("github.py", repo, "mcp__work_hub__merge_pull_request", PR | {"pullNumber": 42}) == "ask"


def test_the_results_comment_goes_out_word_for_word(repo):
    assert "get_me" in evidence(repo, "comment", "--pr", "42").stderr or "pull_request_read" in evidence(repo, "comment", "--pr", "42").stderr
    (repo / "outputs" / "main" / "intent.md").write_text("# Intent\n\n## Done\n\n1. It adds.\n")
    evidence(repo, "record", "--how", "job", "--check", "It adds.", "--why", "adds two numbers", "--result", "pass")
    read_pr(repo)
    tool, args = printed_call(evidence(repo, "comment"))
    assert tool == "add_issue_comment" and args["issue_number"] == 42
    out = run("github.py", repo, "mcp__github__" + tool, args, agent="reporter")["hookSpecificOutput"]
    assert out["permissionDecision"] == "allow"
    body = out["updatedInput"]["body"]
    assert "adds two numbers" in body and body == (repo / "outputs" / "main" / "results-comment.md").read_text()

    # The next one edits that comment, and the description links it.
    posted = {"id": 7, "body": body, "html_url": "https://github.com/scratch/repo/pull/42#issuecomment-7", "user": {"login": "scratch"}}
    read_pr(repo, comments=[posted])
    tool, args = printed_call(evidence(repo, "comment"))
    assert (tool, args["comment_id"]) == ("update_issue_comment", 7)
    assert decision("github.py", repo, "mcp__github__" + tool, args, agent="reporter") == "allow"
    tool, args = printed_call(evidence(repo, "testing", "--summary", "The unit tests cover it."))
    assert tool == "update_pull_request"
    text = run("github.py", repo, "mcp__github__" + tool, args, agent="reporter")["hookSpecificOutput"]["updatedInput"]["body"]
    assert text.startswith("What changed.") and posted["html_url"] in text


def test_a_sign_off_is_kept_until_the_check_runs_again_and_only_the_pr_can_add_one(repo):
    (repo / "outputs" / "main" / "intent.md").write_text("# Intent\n\n## Done\n\n1. It adds.\n")
    evidence(repo, "record", "--how", "job", "--check", "It adds.", "--why", "adds two numbers", "--result", "pass")
    read_pr(repo)
    done = evidence(repo, "comment")
    path = repo / "outputs" / "main" / "results-comment.md"
    body = path.read_text()
    assert "0 of 1 signed off." in body and "- [ ] 1. pass at" in body and "Not signed off yet" in done.stdout

    # The person ticks the box on GitHub, and the next edit keeps it.
    posted = {"id": 7, "body": body.replace("- [ ] 1. pass", "- [x] 1. pass"), "html_url": "https://github.com/scratch/repo/pull/42#issuecomment-7",
              "user": {"login": "scratch"}}
    read_pr(repo, comments=[posted])
    assert "Not signed off yet" not in evidence(repo, "comment").stdout
    assert "1 of 1 signed off." in path.read_text() and "- [x] 1. pass at" in path.read_text()

    # A new run of the check on a new commit clears it.
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "next", "--allow-empty"], check=True)
    evidence(repo, "record", "--how", "job", "--check", "It adds.", "--why", "adds two numbers", "--result", "pass")
    evidence(repo, "comment")
    assert "0 of 1 signed off." in path.read_text() and "- [x]" not in path.read_text()


def test_nothing_is_posted_on_someone_elses_pr(repo):
    read_pr(repo, author="data-engineer")
    assert "opened by data-engineer" in evidence(repo, "comment").stderr
    path = repo / "outputs" / "main" / "results-comment.md"
    path.write_text("x")
    assert mcp(repo, "add_issue_comment", agent="reporter", issue_number=42, body="@%s" % path) == "deny"


def test_the_reporter_posts_only_what_the_script_wrote(repo):
    read_pr(repo)
    assert mcp(repo, "add_issue_comment", agent="reporter", issue_number=42, body="All good.") == "deny"
    assert mcp(repo, "add_issue_comment", issue_number=42, body="All good.") is None


def test_a_body_that_names_a_file_outside_the_outputs_folder_is_denied(repo):
    assert mcp(repo, "add_issue_comment", issue_number=42, body="@%s" % (repo / "small.txt")) == "deny"
    assert mcp(repo, "add_issue_comment", issue_number=42, body="@avery this one's yours") is None


@pytest.mark.parametrize("conclusion, state, expected", [("success", "success", 0), ("failure", "success", 1), ("success", "pending", 1)])
def test_ci_is_recorded_as_a_pass_only_when_every_check_passed(repo, conclusion, state, expected):
    returned(repo, "pull_request_read", pull(), method="get", pullNumber=42)
    returned(repo, "pull_request_read", {"total_count": 1, "check_runs": [{"name": "lint", "status": "completed", "conclusion": conclusion}]}, method="get_check_runs", pullNumber=42)
    returned(repo, "pull_request_read", {"total_count": 1, "sha": "0" * 40, "statuses": [{"context": "unit", "state": state}]}, method="get_status", pullNumber=42)
    done = evidence(repo, "record", "--check", "CI passes.", "--why", "the PR's checks", "--result", "pass", "--ci-pr", "42")
    assert done.returncode == expected, done.stdout + done.stderr


def test_a_half_read_list_of_comments_is_refused(repo):
    returned(repo, "get_me", {"login": "scratch"})
    returned(repo, "pull_request_read", pull(), method="get", pullNumber=42)
    comment = {"id": 1, "body": "x", "html_url": "x", "user": {"login": "review-bot"}}
    returned(repo, "pull_request_read", [comment] * 2, method="get_comments", pullNumber=42, perPage=2)
    assert "Read page 2" in evidence(repo, "comment").stderr


def test_only_the_login_is_saved_from_the_profile(repo):
    read_pr(repo)
    assert "example.invalid" not in (repo / "outputs" / "github" / "me.json").read_text()
