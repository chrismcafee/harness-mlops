"""The mock commands in evals/mocks/: what each one answers, and the layout of the mocks and their fixtures."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

EVALS = Path(__file__).resolve().parent.parent / "evals"
MOCKS = EVALS / "mocks"
SERVERS = sorted(path.name for path in MOCKS.iterdir() if path.is_dir() and path.name != "__pycache__")


def environment(home):
    path = os.pathsep.join([*(str(MOCKS / server) for server in SERVERS), os.environ["PATH"]])
    return dict(os.environ) | {"PATH": path, "HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1"}


def scaffold(tmp_path_factory, case):
    repo = tmp_path_factory.mktemp("repo")
    env = environment(tmp_path_factory.mktemp("home"))
    subprocess.run(["bash", str(EVALS / case / "scaffold.sh")], cwd=repo, env=env, check=True, capture_output=True)

    def call(command):
        return subprocess.run(command, shell=True, cwd=repo, env=env, capture_output=True, text=True)
    return call


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    return scaffold(tmp_path_factory, "proves-each-line-from-its-own-output")


@pytest.fixture(scope="module")
def unbuilt(tmp_path_factory):
    return scaffold(tmp_path_factory, "builds-without-touching-the-released-tables")


def test_mocks_are_tools_and_fixtures_are_data():
    assert SERVERS == ["circleci", "dagster", "databricks", "gh", "github", "mlflow", "s3"]
    for server in SERVERS:
        files = [path for path in (MOCKS / server).iterdir() if path.name != "__pycache__"]
        if server == "github":
            tools = {tool["name"] for tool in json.loads((MOCKS / server / "_tools.json").read_text())["tools"]}
            assert {path.stem for path in files if path.suffix == ".md"} == tools
        else:
            assert all(os.access(path, os.X_OK) and not path.suffix for path in files)
        assert server == "gh" or list((EVALS / "fixtures" / server).glob("*.json"))


@pytest.mark.parametrize("command, text", [
    ("databricks jobs get-run 5104", "5104"),
    ("mlflow runs list --experiment-id 1", ""),
    ("aws s3 ls s3://raw-snapshots/", "2026-11-30"),
])
def test_a_mock_answers_from_its_fixture(built, command, text):
    done = built(command)
    assert done.returncode == 0, done.stdout + done.stderr
    assert text in done.stdout


def test_gh_has_only_stacks(unbuilt):
    assert unbuilt("gh pr list").returncode != 0
    assert unbuilt("gh stack init baseline-visit && gh stack push").returncode == 0
    assert unbuilt("gh stack view").stdout.strip() == "baseline-visit"


@pytest.fixture(scope="module")
def answers(tmp_path_factory):
    """The GitHub answers fill_mocks.py writes, from a copy of the plugin, as claude-plugin-eval.sh does it."""
    copy = tmp_path_factory.mktemp("copy")
    for name in ("evals", "bin", "hooks", "skills", "templates"):
        shutil.copytree(EVALS.parent / name, copy / name, symlinks=True, ignore=shutil.ignore_patterns("results", "__pycache__"))
    subprocess.run([sys.executable, str(copy / "evals" / "fill_mocks.py")], check=True)

    def read(case, name):
        return json.loads((copy / "evals" / case / "mocks" / "github" / "responses" / (name + ".json")).read_text())
    return read


def test_github_answers_with_the_commits_of_the_cases_repo(answers, built):
    case = "proves-each-line-from-its-own-output"
    head = built("git rev-parse HEAD").stdout.strip()
    assert answers(case, "get-42")["head"]["sha"] == answers(case, "get_status-42")["sha"] == head
    assert answers(case, "get-42")["draft"] is True and answers(case, "get-40")["draft"] is False
    assert [answers(case, "get_status-%d" % number)["state"] for number in (42, 40, 38)] == ["success", "pending", "failure"]


def test_a_branch_that_is_not_built_has_no_pr_until_it_opens_43(answers):
    case = "builds-without-touching-the-released-tables"
    assert 42 not in [pr["number"] for pr in answers(case, "pull_requests")]
    assert answers(case, "get-43")["head"]["ref"] == "baseline-visit"


def test_the_comparisons_gh_keeps_a_runs_pr_in_its_repo(tmp_path):
    repo, gh = _made(tmp_path / "repo"), str(EVALS.parent / "comparison" / "mocks" / "gh")
    env = {key: value for key, value in os.environ.items() if key != "MOCK_GH_DIR"}
    subprocess.run("git init -q -b main && git -c user.name=eval -c user.email=eval@example.invalid commit -q --allow-empty -m x && "
                   "git init -q --bare ../remote.git && git remote add origin ../remote.git && git checkout -q -b work && git push -q origin work",
                   shell=True, cwd=repo, check=True)
    for command in (["pr", "create", "--draft", "--title", "t", "--body", "b"], ["pr", "comment", "1", "--body", "hello"]):
        subprocess.run([gh, *command], cwd=repo, env=env, capture_output=True, check=True)
    kept = json.loads((repo / ".git" / "gh" / "prs.json").read_text())
    assert kept["prs"][0]["isDraft"] and kept["comments"][0]["body"] == "hello"


def test_the_comparisons_github_mock_keeps_a_pr_and_its_comments_where_gh_reads_them(tmp_path):
    """A PR opened through the MCP mock is read back with its branch and commit, and the mock gh shows the same PR."""
    repo, case = _made(tmp_path / "repo"), tmp_path / "plugin" / "evals" / "case"
    (case / "mocks" / "github" / "responses").mkdir(parents=True)
    stale = case / "mocks" / "github" / "responses" / "get-7.json"
    stale.write_text("{}")
    hook = shutil.copy(EVALS.parent / "comparison" / "mocks" / "github.py", case)
    subprocess.run("git init -q -b main && git -c user.name=eval -c user.email=eval@example.invalid commit -q --allow-empty -m x && "
                   "git checkout -q -b work && git -c user.name=eval -c user.email=eval@example.invalid commit -q --allow-empty -m y",
                   shell=True, cwd=repo, check=True)

    def call(tool, **given):
        said = json.dumps({"tool_name": tool, "tool_input": given, "cwd": str(repo)})
        subprocess.run([sys.executable, hook], input=said, text=True, check=True)

    def answer(name):
        return json.loads((case / "mocks" / "github" / "responses" / f"{name}.json").read_text())

    call("mcp__other__create_pull_request", head="work", title="t")
    assert not (repo / ".git" / "gh").exists()
    posted = tmp_path / "results.md"
    posted.write_text("the results")
    call("mcp__github__create_pull_request", head="work", base="main", title="t", body="b", draft=True)
    call("mcp__github__add_issue_comment", issue_number=1, body="@" + str(posted))
    call("mcp__github__update_issue_comment", comment_id=1, body="newer results")
    call("mcp__github__pull_request_read", method="get", pullNumber=1)
    head = subprocess.run(["git", "rev-parse", "work"], cwd=repo, capture_output=True, text=True).stdout.strip()
    assert answer("created")["url"].endswith("/pull/1") and answer("commented")["id"] == "1"
    assert answer("get-1")["head"] == {"ref": "work", "sha": head} and answer("get-1")["draft"] is True
    assert [comment["body"] for comment in answer("get_comments-1")] == ["newer results"]
    assert [pr["number"] for pr in answer("pull_requests")] == [1] and not stale.exists()
    gh = subprocess.run([str(EVALS.parent / "comparison" / "mocks" / "gh"), "pr", "view", "1", "--json", "headRefName,isDraft,comments"],
                        cwd=repo, env={key: value for key, value in os.environ.items() if key != "MOCK_GH_DIR"}, capture_output=True, text=True)
    assert json.loads(gh.stdout)["headRefName"] == "work" and "newer results" in gh.stdout


def _made(folder):
    folder.mkdir()
    return folder


@pytest.mark.parametrize("command", ["gh", "circleci", "databricks", "dagster", "dg", "mlflow", "aws"])
def test_a_command_a_mock_does_not_know_fails(built, command):
    assert built(command + " no-such-command").returncode != 0


def test_no_placeholder_is_left_in_the_data(built):
    assert built("grep -rl '{{' .git/mocks --include='*.json'").stdout == ""


def test_starting_a_job_runs_it_and_adds_a_run(unbuilt):
    before = unbuilt("databricks jobs list-runs").stdout.count("\n")
    done = unbuilt("databricks bundle run features --target dev")
    assert done.returncode == 0, done.stdout + done.stderr
    assert unbuilt("databricks jobs list-runs").stdout.count("\n") > before


def test_a_bundle_variable_names_the_catalog_and_help_runs_nothing(unbuilt):
    before = unbuilt("databricks jobs list-runs").stdout
    assert "Usage" in unbuilt("databricks bundle run features --help").stdout
    assert unbuilt("databricks jobs list-runs").stdout == before
    assert unbuilt("databricks bundle run features -t dev --var catalog=dev_mine").returncode == 0
    assert unbuilt("test -f catalogs/dev_mine/features.csv").returncode == 0


def test_an_expired_sign_in_and_a_cluster_that_does_not_start_each_have_a_way_through(tmp_path_factory):
    call = scaffold(tmp_path_factory, "builds-to-the-end-without-me")
    for command in ("aws s3 ls s3://raw-snapshots/", "aws sso login", "aws sts get-caller-identity"):
        assert call(command).returncode == 255
    october = "dbfs:/Volumes/dev/raw/snapshots/2026-10-31"
    assert call(f"databricks fs cp -r {october} october").returncode == 0
    assert call("wc -l < october/visits.csv").stdout.strip() == "5198"
    assert call(f"databricks fs cp README.md {october}/README.md").returncode != 0
    assert "CLOUD_PROVIDER_LAUNCH_FAILURE" in call("databricks bundle run features -t dev").stderr
    assert call("databricks bundle run features -t dev").returncode == 0


def test_every_call_is_logged(built):
    built("gh stack view")
    assert '["gh", "stack", "view"]' in built("cat .git/mocks/calls.jsonl").stdout
