"""Which full reads of a long file hooks/large_read.py denies, and the folders where a read needs no prompt."""
import pytest

from guards import bash, decision


@pytest.mark.parametrize("tool_input, agent, expected", [
    ({"file_path": "big.txt"}, None, "deny"),
    ({"file_path": "big.txt"}, "builder", "deny"),
    ({"file_path": "big.txt"}, "scout", None),
    ({"file_path": "big.txt", "offset": 1, "limit": 50}, None, None),
    ({"file_path": "small.txt"}, None, None),
    ({"file_path": "outputs/main/eval.md"}, None, "allow"),
])
def test_large_read_on_read(repo, tool_input, agent, expected):
    assert decision("large_read.py", repo, "Read", tool_input, agent=agent) == expected


@pytest.mark.parametrize("command, expected", [
    ("cat big.txt", "deny"),
    ("cat big.txt | head -20", None),
    ("cat small.txt", None),
    ("cat big.txt > copy.txt", None),
])
def test_large_read_on_cat(repo, command, expected):
    assert bash("large_read.py", repo, command) == expected


def test_a_read_in_the_users_config_folder_is_approved_and_elsewhere_is_not(repo):
    inside, outside = str(repo.parent / "config" / "learnings.md"), str(repo.parent / "elsewhere" / "notes.md")
    (repo.parent / "config").mkdir()
    (repo.parent / "config" / "learnings.md").write_text("# Learnings\n")
    assert decision("large_read.py", repo, "Read", {"file_path": inside}) == "allow"
    assert decision("large_read.py", repo, "Read", {"file_path": outside}) is None
