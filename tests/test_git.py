"""git: a force push is denied, and only the agents that commit and push may do either."""
import subprocess

import pytest

from guards import bash


@pytest.mark.parametrize("command, expected", [
    ("git push --force origin main", "deny"),
    ("git push -f", "deny"),
    ("git push --force-with-lease", "deny"),
    ("git push --mirror", "deny"),
    ("git -C . push --force", "deny"),
    ('bash -c "git push --force"', "deny"),
    ("git -C . push origin main", None),
    ('git commit -m "say why git push --force is denied"', None),
    ("git push origin main", None),
    ("git status", None),
])
def test_a_force_push_is_denied(repo, command, expected):
    assert bash("shared_data.py", repo, command) == expected


def test_shared_data_asks_before_force_with_lease_where_the_repo_allows_it(repo):
    subprocess.run(["git", "-C", str(repo), "config", "harness-mlops.askForceWithLease", "true"], check=True)
    assert bash("shared_data.py", repo, "git push --force-with-lease") == "ask"
    assert bash("shared_data.py", repo, "git push --force") == "deny"


@pytest.mark.parametrize("agent, command, expected", [
    (None, "git commit -m x", None),
    ("builder", "git commit -m x", None),
    ("reviewer", "git diff main...HEAD", None),
    ("reviewer", "git commit -m x", "deny"),
    ("scout", "git log --oneline", None),
    ("scout", "git push", "deny"),
    ("gardener", "git commit -m x", None),
    ("gardener", "git push origin main", "deny"),
])
def test_which_agents_may_commit_and_push(repo, agent, command, expected):
    assert bash("agent_tools.py", repo, command, agent=agent) == expected
