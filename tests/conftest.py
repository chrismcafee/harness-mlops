"""The scratch git repo each hook test runs in."""
import os
import subprocess

import pytest

# Git sets GIT_DIR and GIT_INDEX_FILE for a commit hook, which would point the scratch repos' git commands at this repo.
for name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
    os.environ.pop(name, None)

BIG = "".join("line %d\n" % n for n in range(400))
SMALL = "".join("line %d\n" % n for n in range(100))


@pytest.fixture
def repo(tmp_path):
    """A git repo on main with a big file, a small file, a test file, and the loop's files in outputs/main/."""
    folder = tmp_path / "repo"
    (folder / "tests").mkdir(parents=True)
    (folder / "outputs" / "main").mkdir(parents=True)
    (folder / "big.txt").write_text(BIG)
    (folder / "small.txt").write_text(SMALL)
    (folder / "tests" / "test_calc.py").write_text("def test_total():\n    assert total([1, 2]) == 3\n")
    (folder / "outputs" / "main" / "intent.md").write_text("# Intent\n")
    (folder / "outputs" / "main" / "eval.md").write_text("# Eval\n")
    for args in (["init", "-q", "-b", "main"], ["config", "user.name", "eval"], ["config", "user.email", "eval@example.invalid"],
                 ["config", "harness-mlops.outputs", "outputs"], ["add", "big.txt", "small.txt", "tests"], ["commit", "-qm", "add files"]):
        subprocess.run(["git", "-C", str(folder), *args], check=True)
    return folder
