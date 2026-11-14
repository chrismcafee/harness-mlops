"""The layout of evals/: the cases, their names, their prompts, and the fixtures."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
EVALS = ROOT / "evals"
PREFIXES = ("understands-", "runs-", "compares-", "proves-", "builds-")
CASES = sorted(path.parent for path in EVALS.glob("*/case.yaml"))
SKILLS = {path.parent.name for path in ROOT.glob("skills/*/SKILL.md")}
AGENTS = {path.stem for path in ROOT.glob("agents/*.md")}


def test_every_case_is_a_folder_at_the_top_of_evals():
    nested = [path for path in EVALS.glob("**/case.yaml") if path.parent not in CASES and "results" not in path.parts]
    assert CASES and not nested


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_a_case_is_named_for_a_line_of_what_good_looks_like(case):
    assert case.name.startswith(PREFIXES)
    assert re.search(r"^name: %s$" % re.escape(case.name), (case / "case.yaml").read_text(), re.M)


@pytest.mark.parametrize("prefix", PREFIXES)
def test_each_prefix_has_a_case_and_a_row_in_the_rules(prefix):
    assert any(case.name.startswith(prefix) for case in CASES)
    assert "| `%s` |" % prefix in (ROOT / ".claude" / "rules" / "evals.md").read_text()


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_a_cases_description_says_what_a_miss_does_and_what_its_result_decides(case):
    description = re.search(r"^description: (.+)$", (case / "case.yaml").read_text(), re.M).group(1)
    assert "A miss " in description and "Its result decides " in description


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_a_cases_prompt_runs_one_step(case):
    prompt = (case / "prompt.md").read_text().split("---\n", 2)[2].strip()
    skill = re.match(r"/harness-mlops:([a-z-]+) ", prompt)
    agent = re.match(r"use the ([a-z]+) agent to ", prompt)
    assert (skill and skill.group(1) in SKILLS) or (agent and agent.group(1) in AGENTS), prompt
    if skill and skill.group(1) == "eval":
        assert "disallowed_tools: [Agent]" in (case / "prompt.md").read_text()
    assert len(prompt.split()) <= 20 and "\n" not in prompt


def test_the_shared_fixture_has_no_loop_files():
    assert not [path for path in (EVALS / "fixtures" / "repo").rglob("*") if path.name in ("intent.md", "eval.md", "build.md", "evidence.nt")]
