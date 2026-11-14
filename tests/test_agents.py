"""Each agent's own limits, from hooks/agent_tools.py: its harness-evidence subcommands and the files it may write."""
import pytest

from guards import bash, decision


@pytest.mark.parametrize("agent, command, expected", [
    ("scout", "harness-evidence folder", "deny"),
    ("referee", "harness-evidence stale", None),
    ("referee", "harness-evidence stack", "deny"),
    ("referee", "harness-evidence record --proves x --result pass", "deny"),
    ("reporter", "harness-evidence comment", None),
    ("reporter", "harness-evidence testing --summary x", None),
    ("reporter", "harness-evidence cause x", "deny"),
    ("triage", "harness-evidence cause x", None),
    ("triage", "harness-evidence fails --dry-run", None),
    ("triage", "harness-evidence fails", "deny"),
    ("triage", "rm calc.py", "deny"),
])
def test_what_each_agent_may_run(repo, agent, command, expected):
    assert bash("agent_tools.py", repo, command, agent=agent) == expected


def test_triage_writes_only_fails_md(repo):
    assert decision("agent_tools.py", repo, "Write", {"file_path": "outputs/main/fails.md", "content": "x"}, agent="triage") is None
    assert decision("agent_tools.py", repo, "Write", {"file_path": "outputs/main/eval.md", "content": "x"}, agent="triage") == "deny"
    assert decision("agent_tools.py", repo, "Write", {"file_path": "calc.py", "content": "x"}, agent="triage") == "deny"
