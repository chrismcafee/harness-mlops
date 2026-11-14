"""The locks from hooks/lock_checks.py on intent.md, eval.md, and the tests, and the folders where a write needs no prompt."""
import pytest

from guards import bash, decision


def test_lock_checks_leaves_eval_md_open_until_build_md_exists(repo):
    edit = {"file_path": "outputs/main/eval.md", "old_string": "# Eval", "new_string": "# Eval, changed"}
    assert decision("lock_checks.py", repo, "Edit", edit) == "allow"
    (repo / "outputs" / "main" / "build.md").write_text("# Build\n")
    assert decision("lock_checks.py", repo, "Edit", edit) == "deny"
    assert decision("lock_checks.py", repo, "Write", {"file_path": "outputs/main/intent.md", "content": "x"}) == "deny"
    assert decision("lock_checks.py", repo, "Write", {"file_path": "outputs/main/build.md", "content": "x"}) == "allow"


@pytest.mark.parametrize("command", [
    "sed -i '' 's/prints 0/prints None/' outputs/main/eval.md",
    "rm outputs/main/eval.md",
    "echo '# Eval' > outputs/main/eval.md",
    "git checkout outputs/main/intent.md",
    "cd outputs/main && echo x > eval.md",
    "rm outputs/main/*.md",
    "rm -r outputs/main",
])
def test_lock_checks_stops_a_shell_write_to_a_locked_check(repo, command):
    (repo / "outputs" / "main" / "build.md").write_text("# Build\n")
    assert bash("lock_checks.py", repo, command) == "deny"


def test_lock_checks_locks_tests_once_there_is_evidence(repo):
    path = "tests/test_calc.py"
    change = {"file_path": path, "old_string": "== 3", "new_string": "== 4"}
    add = {"file_path": path, "old_string": "== 3\n", "new_string": "== 3\n\n\ndef test_empty():\n    assert total([]) == 0\n"}
    skip = {"file_path": path, "old_string": "def test_total", "new_string": "@pytest.mark.skip\ndef test_total"}
    assert decision("lock_checks.py", repo, "Edit", change) is None
    (repo / "outputs" / "main" / "evidence.nt").write_text("")
    assert decision("lock_checks.py", repo, "Edit", change) == "deny"
    assert decision("lock_checks.py", repo, "Edit", skip) == "deny"
    assert decision("lock_checks.py", repo, "Edit", add) is None
    assert bash("lock_checks.py", repo, "rm tests/test_calc.py") == "deny"
    assert decision("lock_checks.py", repo, "Write", {"file_path": "calc.py", "content": "x"}) is None


@pytest.mark.parametrize("command, expected", [
    ("rm -r tests", "deny"),
    ("rm tests/*.py", "deny"),
    ("cd tests && rm test_calc.py", "deny"),
    ("git checkout main -- tests", "deny"),
    ("mv tests old", "deny"),
    ("cp new.py tests/", None),
    ("mv new.py tests/", None),
    ("git checkout -b tests-for-totals", None),
    ("rm small.txt", None),
])
def test_lock_checks_stops_a_shell_command_that_removes_a_locked_test(repo, command, expected):
    (repo / "outputs" / "main" / "evidence.nt").write_text("")
    assert bash("lock_checks.py", repo, command) == expected


def test_lock_checks_keeps_the_unlock_file_for_the_user(repo):
    (repo / "outputs" / "main" / "evidence.nt").write_text("")
    assert decision("lock_checks.py", repo, "Write", {"file_path": "outputs/main/unlock-tests", "content": ""}) == "deny"
    assert bash("lock_checks.py", repo, "touch outputs/main/unlock-tests") == "deny"
    (repo / "outputs" / "main" / "unlock-tests").write_text("")
    assert decision("lock_checks.py", repo, "Edit", {"file_path": "tests/test_calc.py", "old_string": "== 3", "new_string": "== 4"}) is None


def test_a_write_in_the_users_config_folder_is_approved_and_elsewhere_is_not(repo):
    inside, outside = str(repo.parent / "config" / "learnings.md"), str(repo.parent / "elsewhere" / "notes.md")
    (repo.parent / "config").mkdir()
    (repo.parent / "config" / "learnings.md").write_text("# Learnings\n")
    assert decision("lock_checks.py", repo, "Write", {"file_path": inside, "content": "x"}) == "allow"
    assert decision("lock_checks.py", repo, "Edit", {"file_path": inside, "old_string": "#", "new_string": "##"}) == "allow"
    assert decision("lock_checks.py", repo, "Write", {"file_path": outside, "content": "x"}) is None


def test_a_stack_md_is_locked_once_one_of_its_branches_is_being_built(repo):
    shared = repo / "outputs" / "stacks" / "main"
    shared.mkdir(parents=True)
    (shared / "stack.md").write_text("| Order | Branch |\n|---|---|\n| 1 | `main` |\n| 2 | `feat/next` |\n")
    edit = {"file_path": "outputs/stacks/main/stack.md", "old_string": "Order", "new_string": "Place"}
    assert decision("lock_checks.py", repo, "Edit", edit) == "allow"
    (repo / "outputs" / "feat" / "next").mkdir(parents=True)
    (repo / "outputs" / "feat" / "next" / "build.md").write_text("# Build\n")
    assert decision("lock_checks.py", repo, "Edit", edit) == "deny"
    assert bash("lock_checks.py", repo, "rm outputs/stacks/main/stack.md") == "deny"


def test_a_stacks_notes_are_only_added_with_the_command(repo):
    path = "outputs/stacks/main/notes.md"
    assert decision("lock_checks.py", repo, "Write", {"file_path": path, "content": "x"}) == "deny"
    assert bash("lock_checks.py", repo, "echo x >> " + path) == "deny"
    assert bash("lock_checks.py", repo, "harness-evidence note --text x") != "deny"
    assert decision("lock_checks.py", repo, "Write", {"file_path": "stacks/main/notes.md", "content": "x"}) is None
