"""What harness-evidence prints for recorded runs: the trip count that stops the Build loop, and the files in examples/.

These tests cover the part of grading that code does. harness-evidence is the only grader that isn't a model:
it refuses a pass when a metric is outside its bound, and it keeps a credential or a session's own files out of the evidence.
The comparison behind a run is a script or query the agent writes for that job, and the agent records the result it read.
So record --script saves that script beside the run's output, and the referee agent reads both.

Each test runs the script in a scratch git repo whose loop files are in its own outputs/ folder.
"""
import os
import re
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVIDENCE = os.path.join(ROOT, "bin", "harness-evidence")
EXAMPLES = os.path.join(ROOT, "examples")
CHECK = "total() skips None values."
VARIES = re.compile(r"\b[0-9a-f]{12}\b|\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")  # run and cause ids, and the time a record was written


def git(folder, *args):
    subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True)


def evidence(folder, *args):
    done = subprocess.run([EVIDENCE, *args], cwd=str(folder), capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout


def scratch(tmp_path, branch):
    folder = tmp_path / "repo"
    folder.mkdir()
    for args in (["init", "-q", "-b", branch], ["config", "user.name", "eval"], ["config", "user.email", "eval@example.invalid"],
                 ["config", "harness-mlops.outputs", "outputs"]):
        git(folder, *args)
    (folder / ".git" / "info" / "exclude").write_text("outputs/\n")
    return folder


def fail_on_a_new_commit(folder, n):
    (folder / "calc.py").write_text("# try %d\n" % n)
    git(folder, "add", "calc.py")
    git(folder, "commit", "-qm", "try %d" % n)
    (folder / "out.txt").write_text("TypeError on None\n")
    evidence(folder, "record", "--how", "job", "--check", CHECK, "--why", "runs the check in eval.md", "--result", "fail")
    evidence(folder, "cause", "--check", CHECK, "--cause", "stack", "--why", "TypeError on None", "--output", "out.txt", "--base", "HEAD")


def test_trips_stops_the_loop_on_the_fourth_fail_the_branch_caused(tmp_path):
    folder = scratch(tmp_path, "main")
    for n in (1, 2, 3):
        fail_on_a_new_commit(folder, n)
        assert not evidence(folder, "trips").startswith("stop")
    fail_on_a_new_commit(folder, 4)
    assert evidence(folder, "trips").startswith("stop")


def test_the_examples_are_what_the_script_prints_today(tmp_path):
    """The ids are random and each record has the time it was written, so both are masked before comparing."""
    done = subprocess.run([os.path.join(EXAMPLES, "make.sh"), str(tmp_path)], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    for name in ("evidence.nt", "results-comment.md", "fails-comment.md"):
        with open(os.path.join(EXAMPLES, name)) as kept, open(tmp_path / name) as fresh:
            assert VARIES.sub("<varies>", fresh.read()) == VARIES.sub("<varies>", kept.read()), name


def test_branches_in_a_stack_see_each_others_progress_and_notes_from_any_worktree(tmp_path):
    folder = scratch(tmp_path, "feat/low")
    git(folder, "config", "harness-mlops.outputs", str(folder / "outputs"))
    git(folder, "commit", "-qm", "low", "--allow-empty")
    git(folder, "worktree", "add", "-qb", "feat/high", str(tmp_path / "high"))
    assert "no stack.md lists feat/low" in evidence(folder, "stack")
    shared = folder / "outputs" / "stacks" / "feat" / "low"
    shared.mkdir(parents=True)
    with open(os.path.join(ROOT, "templates", "stack", "stack.md")) as handle:
        (shared / "stack.md").write_text(handle.read().replace("<bottom branch>", "feat/low").replace("<next branch>", "feat/high"))
    assert "needs a sync" not in evidence(tmp_path / "high", "stack")
    fail_on_a_new_commit(folder, 1)
    evidence(folder, "note", "--text", "renamed total() to\nsum_all(), which feat/high calls")
    seen = evidence(tmp_path / "high", "stack")
    assert str(shared / "stack.md") in seen
    assert re.search(r"- `feat/low`: at \w{7}, 1 fail", seen)
    assert re.search(r"> `feat/high`: .*latest `feat/low`, so it needs a sync", seen)
    assert "`feat/low`: renamed total() to sum_all(), which feat/high calls\n" in seen


def refused(folder, *args):
    """What the script says when it turns a call down."""
    done = subprocess.run([EVIDENCE, *args], cwd=str(folder), capture_output=True, text=True)
    assert done.returncode != 0, done.stdout
    return done.stderr


def recorded(folder):
    path = folder / "outputs" / "main" / "evidence.nt"
    return path.read_text() if path.exists() else ""


def committed(tmp_path):
    folder = scratch(tmp_path, "main")
    git(folder, "commit", "-qm", "start", "--allow-empty")
    return folder


def commit_file(folder, name, text):
    (folder / name).write_text(text)
    git(folder, "add", name)
    git(folder, "commit", "-qm", "change " + name)


@pytest.mark.parametrize("metric", ["mae=0.31,baseline=0.25,within=0.02", "coverage=0.70,min=0.85", "rows=12,max=10"])
def test_a_number_outside_its_bound_is_never_recorded_as_a_pass(tmp_path, metric):
    folder = committed(tmp_path)
    run = ("record", "--how", "job", "--check", CHECK, "--why", "runs the check in eval.md", "--metric", metric)
    assert "outside its bound" in refused(folder, *run, "--result", "pass")
    assert not recorded(folder)
    evidence(folder, *run, "--result", "fail")
    assert CHECK in recorded(folder)


def test_a_script_written_for_a_check_is_saved_beside_its_output(tmp_path):
    folder = committed(tmp_path)
    (folder / "out.txt").write_text("0 of 37 rows differ\n")
    (folder / "compare.py").write_text("print('0 of 37 rows differ')\n")
    evidence(folder, "record", "--check", CHECK, "--why", "0 of 37 rows differ", "--result", "pass", "--command", "python compare.py",
             "--output", "out.txt", "--script", "compare.py")
    saved = re.search(r'<urn:ev:script> "(out/[0-9a-f]{12}-compare\.py)"', recorded(folder))
    assert saved and (folder / "outputs" / "main" / saved.group(1)).read_text() == (folder / "compare.py").read_text()


def test_a_run_says_what_decided_it_and_the_comment_names_the_test(tmp_path):
    folder = committed(tmp_path)
    run = ("record", "--check", CHECK, "--why", "skips the None", "--result", "pass")
    assert "--how" in refused(folder, *run)
    assert "--test" in refused(folder, *run, "--how", "test")
    assert "--script" in refused(folder, *run, "--how", "script")
    evidence(folder, *run, "--how", "test", "--test", "tests/test_calc.py::test_total_skips_none", "--exercises", "sums a list with a None in it")
    evidence(folder, "record", "--check", "The docstring says what total() skips.", "--why", "it names None", "--result", "pass", "--how", "judge")
    comment = evidence(folder, "render")
    assert "| Repo test `tests/test_calc.py::test_total_skips_none`: sums a list with a None in it |" in comment
    assert "| LLM judge |" in comment and "1 decided by code, 1 by an LLM judge." in comment


def test_a_script_written_for_a_check_is_shown_in_the_comment_unless_it_has_a_local_path(tmp_path):
    folder = committed(tmp_path)
    (folder / "compare.py").write_text("print('0 of 37 rows differ')\n")
    (folder / "count.py").write_text("print(open('/Users/someone/rows.csv').read())\n")
    evidence(folder, "record", "--check", CHECK, "--why", "0 of 37 rows differ", "--result", "pass", "--script", "compare.py")
    evidence(folder, "record", "--check", "It counts.", "--why", "37 rows", "--result", "pass", "--script", "count.py")
    comment = evidence(folder, "render")
    assert "| Script `compare.py` |" in comment and "````py\nprint('0 of 37 rows differ')\n````" in comment
    assert "`count.py`, for It counts.: not shown" in comment and "/Users/" not in comment


def test_a_credential_in_a_script_is_never_stored(tmp_path):
    folder = committed(tmp_path)
    (folder / "compare.py").write_text("TOKEN = '" + "dapi" + "0123456789abcdef" * 2 + "'\n")
    assert "credential" in refused(folder, "record", "--check", CHECK, "--why", "runs the check", "--result", "pass", "--script", "compare.py")
    assert not recorded(folder)


def test_a_credential_in_an_output_is_never_stored(tmp_path):
    folder = committed(tmp_path)
    (folder / "out.txt").write_text("token: " + "dapi" + "0123456789abcdef" * 2 + "\n")
    assert "credential" in refused(folder, "record", "--how", "job", "--check", CHECK, "--why", "runs the check", "--result", "pass", "--output", "out.txt")
    assert not recorded(folder)


@pytest.mark.parametrize("wording", ["Claude ran the check.", "Every line of done passes.", "The check in eval.md passes."])
def test_wording_about_the_harness_is_kept_off_the_pr(tmp_path, wording):
    assert "doesn't go on a PR" in refused(committed(tmp_path), "reword", "--check", CHECK, "--as", wording)


def test_a_pass_goes_stale_only_when_a_file_it_covers_changes_until_it_is_carried(tmp_path):
    folder = committed(tmp_path)
    commit_file(folder, "calc.py", "# one\n")
    evidence(folder, "record", "--how", "job", "--check", CHECK, "--why", "runs the check", "--result", "pass", "--covers", "calc.py")
    commit_file(folder, "notes.txt", "one\n")
    assert "changed" not in evidence(folder, "stale")
    commit_file(folder, "calc.py", "# two\n")
    assert "changed" in evidence(folder, "stale")
    evidence(folder, "carry", "--check", CHECK, "--why", "only a comment changed")
    assert "carried" in evidence(folder, "stale")
    commit_file(folder, "calc.py", "# three\n")
    assert "carried" not in evidence(folder, "stale")


def test_a_fail_needs_the_output_that_shows_its_cause(tmp_path):
    folder = committed(tmp_path)
    evidence(folder, "record", "--how", "job", "--check", CHECK, "--why", "runs the check", "--result", "fail")
    assert "--output" in refused(folder, "cause", "--check", CHECK, "--cause", "main", "--why", "fails there too")


def test_a_retired_run_leaves_the_results_and_stays_in_the_file(tmp_path):
    folder = committed(tmp_path)
    evidence(folder, "record", "--how", "job", "--check", CHECK, "--job", "old_name", "--why", "runs the check", "--result", "fail")
    evidence(folder, "retire", "--check", CHECK, "--job", "old_name", "--why", "the job was renamed")
    assert "old_name" not in evidence(folder, "stale")
    assert "old_name" in recorded(folder)
