"""The templates: each one is listed and used, each path to one exists, the records match the code, and the script fills them in."""
import importlib.util
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEMPLATES = {str(path.relative_to(ROOT / "templates")) for path in (ROOT / "templates").rglob("*.*")} - {"README.md"}
USERS = [*ROOT.glob("skills/*/SKILL.md"), *ROOT.glob("agents/*.md")]
SCRIPTS = {"observability/evidence.nt": "skills/eval/scripts/evidence.py", "observability/trace.nt": "hooks/trace.py"}


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location("evidence_script", ROOT / "skills" / "eval" / "scripts" / "evidence.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_index_lists_every_template():
    assert set(re.findall(r"^\| `([\w./-]+)` \|", (ROOT / "templates" / "README.md").read_text(), re.M)) == TEMPLATES


def test_every_path_to_a_template_exists_and_every_template_is_used():
    named = {path for user in USERS for path in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/templates/([\w./-]+\.\w+)", user.read_text())}
    named |= set(re.findall(r'template\("([\w./-]+)"\)', (ROOT / "skills" / "eval" / "scripts" / "evidence.py").read_text()))
    assert named | set(SCRIPTS) == TEMPLATES


@pytest.mark.parametrize("record", SCRIPTS)
def test_a_record_has_the_fields_the_code_writes(record):
    code = (ROOT / SCRIPTS[record]).read_text()
    written = {"urn:ev:" + name for name in re.findall(r'\((?:subject, )?EV \+ "([\w:]+)"(?:,| \+ label,)', code)}
    written |= {"http://www.w3.org/ns/prov#" + name for name in re.findall(r'\((?:subject, )?PROV \+ "(\w+)",', code)}
    written |= {"urn:ev:" + name for name in re.findall(r'_tokens": "(\w+)"', code)}
    shown = set(re.findall(r"^<[^>]*> <([^>]*)>", (ROOT / "templates" / record).read_text(), re.M))
    assert {name.replace("{{label}}", "") for name in shown} - {"http://www.w3.org/1999/02/22-rdf-syntax-ns#type"} == written


def test_a_record_shows_each_kind_the_code_writes():
    for record, path in SCRIPTS.items():
        written = set(re.findall(r'RDF_TYPE, iri\((?:EV|PROV) \+ "(\w+)"', (ROOT / path).read_text()))
        assert set(re.findall(r"#type> <[^>]*?(\w+)> \.$", (ROOT / "templates" / record).read_text(), re.M)) == written


def test_fill_leaves_out_what_is_empty_and_keeps_the_text_it_is_given(script):
    form = "a\n\n{{note}}\n\n{{#rows}}\n| x |{{#jobs}} job |{{/jobs}}\n{{rows}}\n{{/rows}}\nend\n"
    assert script.fill(form, note="", rows="", jobs="") == "a\n\nend\n"
    assert script.fill(form, note="n\\1 {{rows}}", rows="r", jobs=True) == "a\n\nn\\1 {{rows}}\n\n| x | job |\nr\nend\n"


def test_the_fails_template_has_the_groups_the_script_checks(script):
    text = script.template("branch/fails.md")
    assert re.findall(r"(?m)^\*\*(.+?)(?:,| <|:)", text) == ["Already fails on main", "Changes from run to run", "Not traced", "Caused by this"]
    assert all(any(group.startswith(label) for group in re.findall(r"(?m)^\*\*(.+)", text)) for label in script.CAUSES.values())


def test_no_slot_is_left_in_a_comment(script):
    row = ("train", "differs", "main")
    assert "{{" not in script.fails_comment([row], "text") + script.fails_comment([], "", "https://example.com/") + script.render_testing("It runs.", "x")
    assert script.fails_comment([row], "text").startswith(script.QUOTE_HEAD)
    assert script.fails_comment([], "", "https://example.com/").startswith(script.NO_FAILS)
