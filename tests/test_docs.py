"""Drift between the docs and the code: a doc that names a missing file, a table that disagrees with frontmatter, and the like."""
import glob
import json
import os
import re
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = ["README.md", "harness.md", "evals/README.md", "comparison/README.md"] + sorted(glob.glob("docs/*.md", root_dir=ROOT) + glob.glob(".claude/rules/*.md", root_dir=ROOT))
PATH = re.compile(r"`([A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+\.(?:md|py|json|sh|yaml|toml|nt))`")
# Paths a doc gives as an example of a work repo's or a user's file, not a file here.
NOT_HERE = {".claude/settings.local.json", "tests/test_loader.py", "outputs/main/eval.md", ".git/info/exclude"}
MODELS = {"claude-opus-5-5": "opus 5.5"}


def read(path):
    with open(os.path.join(ROOT, path)) as handle:
        return handle.read()


def frontmatter(path):
    block = read(path).split("---")[1]
    return dict(line.split(":", 1) for line in block.strip().splitlines() if ":" in line and not line.startswith("#"))


def rows(doc):
    """Each table row in a doc, keyed by its first cell with backticks removed."""
    found = {}
    for line in read(doc).splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) > 2:
            found.setdefault(cells[0].strip("`"), cells)
    return found


AGENTS = sorted(os.path.basename(path)[:-3] for path in glob.glob(os.path.join(ROOT, "agents", "*.md")))
SKILLS = sorted(os.path.basename(os.path.dirname(path)) for path in glob.glob(os.path.join(ROOT, "skills", "*", "SKILL.md")))


@pytest.mark.parametrize("doc", DOCS)
def test_every_file_a_doc_names_exists(doc):
    folders = (ROOT, os.path.join(ROOT, os.path.dirname(doc)))
    missing = [path for path in PATH.findall(read(doc)) if path not in NOT_HERE and not any(os.path.exists(os.path.join(folder, path)) for folder in folders)]
    assert not missing


@pytest.mark.parametrize("agent", AGENTS)
def test_an_agents_row_matches_its_frontmatter(agent):
    fields = frontmatter("agents/%s.md" % agent)
    model = fields["model"].strip()
    row = rows("docs/architecture.md")[agent]
    assert row[1] == MODELS.get(model, model)
    assert row[2] == fields["tools"].strip()


@pytest.mark.parametrize("skill", SKILLS)
def test_a_skills_row_matches_its_frontmatter(skill):
    model = frontmatter("skills/%s/SKILL.md" % skill)["model"].strip()
    assert rows("docs/architecture.md")[skill][2] == MODELS.get(model, model)
    assert "harness-mlops:%s" % skill in read("README.md") + read("docs/workflow.md")


@pytest.mark.parametrize("doc", [doc for doc in DOCS if not doc.startswith(".claude")])
def test_a_heading_names_its_section(doc):
    text = re.sub(r"```.*?```", "", read(doc), flags=re.S)
    for heading in re.findall(r"^#+ (.*)$", text, re.M):
        asks = heading.endswith("?") or re.match(r"(Why|What|Where|How)\b", heading)
        assert not asks or (doc, heading) == ("evals/README.md", "What good looks like"), heading


@pytest.mark.parametrize("page", ["architecture", "workflow", "troubleshooting"])
def test_a_docs_page_has_its_diagram(page):
    assert "```mermaid" in read("docs/%s.md" % page)


def test_architecture_opens_with_its_diagram():
    assert re.match(r"# Architecture\n\n## Overview\n\n```mermaid\n", read("docs/architecture.md"))


def test_the_workflow_diagram_shows_each_reader_of_the_writing_rules():
    diagram = read("docs/workflow.md").split("```mermaid")[1].split("```")[0]
    names = {node: name for node, name in re.findall(r'(\w+)\["([\w-]+)<br/>', diagram)}
    shown = {names[node] for node in re.findall(r"writing -\..*-?> (\w+)$", diagram, re.M)}
    readers = {part for part in SKILLS if "references/tropes.md" in read("skills/%s/SKILL.md" % part)}
    readers |= {part for part in AGENTS if "references/tropes.md" in read("agents/%s.md" % part)}
    assert shown == readers
    for part in readers:
        path = "skills/%s/SKILL.md" if part in SKILLS else "agents/%s.md"
        assert "references/unlisted-patterns.md" in read(path % part), part


def test_the_build_skill_starts_the_builder_agent_and_then_eval():
    """A forked skill ends the turn with the agent's report, so the build skill runs in the main session and invokes Eval itself."""
    assert "context" not in frontmatter("skills/build/SKILL.md")
    steps = read("skills/build/SKILL.md")
    assert steps.index("`harness-mlops:builder` agent in the foreground") < steps.index("Invoke the `harness-mlops:eval` skill")


def test_every_hook_script_is_in_the_architecture_doc():
    scripts = set(re.findall(r"hooks/(\w+\.py)", read("hooks/hooks.json")))
    assert scripts
    for script in scripts:
        assert script in read("docs/architecture.md"), script


def test_an_agent_is_only_allowed_subcommands_that_exist():
    allowed = set(re.findall(r'"(\w+)"', re.search(r"EVIDENCE = \{(.*?)\n\}", read("hooks/agent_tools.py"), re.S).group(1)))
    defined = set(re.findall(r'add_parser\("([\w-]+)"', read("skills/eval/scripts/evidence.py")))
    assert allowed - set(AGENTS) <= defined


def test_harness_md_is_under_6000_characters():
    assert len(read("harness.md")) < 6000


def test_the_plugin_and_the_marketplace_have_the_same_description():
    plugin = json.loads(read(".claude-plugin/plugin.json"))
    listed = json.loads(read(".claude-plugin/marketplace.json"))["plugins"][0]
    assert plugin["description"] == listed["description"]


def test_the_examples_page_lists_every_file():
    listed = read("examples/README.md").split("## Files from this change")[1].split("\n## ")[0]
    for name in set(os.listdir(os.path.join(ROOT, "examples"))) - {"README.md"}:
        assert "`%s`" % name in listed, name


def test_each_of_the_users_files_has_an_example():
    """A user's file is one named by its full path, or by a bare lowercase name that no file outside .claude/rules/ has."""
    prompts = ["harness.md"] + [path for top in ("skills", "agents", "docs") for path in glob.glob(top + "/**/*.md", root_dir=ROOT, recursive=True)]
    text = "\n".join(read(path) for path in prompts)
    tracked = subprocess.run(["git", "-C", ROOT, "ls-files", ":!.claude/rules"], capture_output=True, text=True, check=True).stdout.splitlines()
    named = set(re.findall(r"`([a-z0-9_-]+)\.md`", text)) - {os.path.basename(path)[:-3] for path in tracked}
    named |= set(re.findall(r"\.config/harness-mlops/([\w-]+)\.md", text))
    assert {name + ".example.md" for name in named} == set(os.listdir(os.path.join(ROOT, "config"))) - {"README.md"}


def test_every_registered_hook_is_an_executable_script():
    events = json.loads(read("hooks/hooks.json"))["hooks"]
    commands = {hook["command"] for groups in events.values() for group in groups for hook in group["hooks"]}
    assert commands
    for command in commands:
        path = command.strip('"').replace("${CLAUDE_PLUGIN_ROOT}", ROOT)
        assert os.access(path, os.X_OK), path


def test_nothing_says_shape_for_a_format():
    """The author's list of AI wording has "shape". The files that list the wording, and the comparison's sample repos, are left out."""
    lists = [":!skills/build/references/*tropes.md", ":!skills/build/references/writing-style.md", ":!skills/build/references/unlisted-patterns.md", ":!comparison/fixtures", ":!tests/test_docs.py", ":!.claude/rules/drift.md"]
    found = subprocess.run(["git", "grep", "--untracked", "-niwE", "shaped?|shapes", "--", ".", *lists], cwd=ROOT, capture_output=True, text=True).stdout
    assert not found, found


def test_docs_have_no_history_notes():
    """A README or a page in docs/ says how things are. What changed goes in the commit message."""
    history = re.compile(r"\b(from before (this|that|the)|(has|have) changed since|changed (after|since) (this|that|the) run|an earlier (draft|version)|used to (be|have|do|run|say)|previously|formerly)\b", re.I)
    pages = [doc for doc in DOCS if not doc.startswith(".claude/")] + ["examples/README.md", "templates/README.md"]
    found = [f"{doc}:{number}: {match.group()}" for doc in pages for number, line in enumerate(read(doc).splitlines(), 1) if (match := history.search(line))]
    assert not found, found



def test_written_files_have_no_typed_decoration():
    """An em or en dash, a unicode arrow, a curly quote, or an ellipsis character is a sign a model wrote the line. The downloaded tropes list has them as examples."""
    marks = "[" + "".join(chr(code) for code in (0x2014, 0x2013, 0x2192, 0x2190, 0x21D2, 0x201C, 0x201D, 0x2018, 0x2019, 0x2026)) + "]"
    found = subprocess.run(["git", "grep", "--untracked", "-nIE", marks, "--", ".", ":!skills/build/references/tropes.md"], cwd=ROOT, capture_output=True, text=True).stdout
    assert not found, found
