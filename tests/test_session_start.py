"""What a session starts with, from hooks/session_start.py."""
import os

from guards import run


def test_session_start_loads_harness_md_with_the_folders_filled_in(repo):
    out = run("session_start.py", repo, None, None, event="SessionStart")
    text = out["hookSpecificOutput"]["additionalContext"]
    assert text.startswith("# The loop")
    assert "${" not in text
    assert os.path.realpath(str(repo / "outputs")) in text
