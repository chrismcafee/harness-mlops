"""What hooks/trace.py records, and the folder it records it in."""
import json
import os
import subprocess
import sys

from guards import ROOT, bash, run


def test_a_deny_is_recorded_in_the_trace(repo):
    assert bash("shared_data.py", repo, "git push --force") == "deny"
    trace = (repo / "outputs" / "trace.nt").read_text()
    assert "Decision" in trace and '"deny"' in trace


def test_trace_appends_each_call(repo):
    assert run("trace.py", repo, "Bash", {"command": "git status"}, event="PostToolUse") is None
    assert run("trace.py", repo, "Read", {"file_path": "small.txt"}, agent="scout", event="PostToolUse") is None
    trace = (repo / "outputs" / "trace.nt").read_text()
    assert '"Bash"' in trace and '"Read"' in trace and "scout" in trace


def test_outputs_default_to_the_state_folder_outside_the_repo(repo):
    subprocess.run(["git", "-C", str(repo), "config", "--unset", "harness-mlops.outputs"], check=True)
    assert bash("shared_data.py", repo, "git push --force") == "deny"
    found = list((repo.parent / "state" / "outputs").glob("repo-*/trace.nt"))
    assert len(found) == 1 and not (repo / "outputs" / "trace.nt").exists()


def git(folder, *args):
    subprocess.run(["git", "-C", str(folder), "-c", "user.name=eval", "-c", "user.email=eval@example.invalid", *args], check=True, capture_output=True)


def report(repo, *args):
    done = subprocess.run([sys.executable, os.path.join(ROOT, "skills", "eval", "scripts", "trace_report.py"), "--json", *args], cwd=repo, capture_output=True, text=True)
    return json.loads(done.stdout) if done.returncode == 0 else done.stderr


def test_each_call_has_the_branch_of_its_worktree(repo):
    git(repo, "commit", "--allow-empty", "-m", "x")
    other = repo.parent / "other"
    git(repo, "worktree", "add", "-b", "team/fix", str(other))
    run("trace.py", repo, "Bash", {"command": "ls"}, event="PostToolUse")
    run("trace.py", other, "Bash", {"command": "ls"}, event="PostToolUse")
    run("trace.py", repo, "Edit", {"file_path": str(other / "a.py")}, event="PostToolUse")
    assert bash("shared_data.py", other, "git push --force") == "deny"
    both = report(repo, "--branch", "team/fix", "--branch", "main")
    fix = report(repo, "--branch", "team/fix")
    assert (both["tool_calls"], fix["tool_calls"], len(fix["decisions"])) == (3, 2, 1)
    assert fix["by_tool"] == {"Bash": 1, "Edit": 1}
    assert str(other) not in (repo / "outputs" / "trace.nt").read_text()
    assert "is on gone" in report(repo, "--branch", "gone")


def test_a_call_with_no_branch_checked_out_is_still_recorded(repo):
    git(repo, "commit", "--allow-empty", "-m", "x")
    git(repo, "checkout", "--detach")
    run("trace.py", repo, "Bash", {"command": "ls"}, event="PostToolUse")
    assert report(repo)["tool_calls"] == 1 and "urn:ev:branch" not in (repo / "outputs" / "trace.nt").read_text()


def test_a_sessions_tokens_are_split_between_its_branches(repo):
    """Each Stop records the session's running total, so a branch counts only what its own turns added."""
    lines = []
    for turn, (branch, total) in enumerate([("main", 100), ("fix", 130), ("fix", 170), ("main", 200)]):
        subject = "<urn:ev:usage:%d>" % turn
        lines += ['%s <urn:ev:session> <urn:ev:session:s> .' % subject, '%s <urn:ev:model> "opus" .' % subject, '%s <urn:ev:branch> "%s" .' % (subject, branch),
                  '%s <http://www.w3.org/ns/prov#startedAtTime> "2026-12-01T00:0%d:00Z" .' % (subject, turn), '%s <urn:ev:inputTokens> "%d" .' % (subject, total)]
    (repo / "outputs").mkdir(exist_ok=True)
    (repo / "outputs" / "trace.nt").write_text("\n".join(lines) + "\n")
    tokens = [report(repo, *args)["tokens"]["main | opus"]["input_tokens"] for args in ([], ["--branch", "main"], ["--branch", "fix"])]
    assert tokens == [200, 130, 70]
