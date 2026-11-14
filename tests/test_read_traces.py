"""What evals/read_traces.py reports for a small trace."""
import importlib.util
import pathlib

spec = importlib.util.spec_from_file_location("read_traces", pathlib.Path(__file__).parent.parent / "evals" / "read_traces.py")
read_traces = importlib.util.module_from_spec(spec)
spec.loader.exec_module(read_traces)


def call(caller, call_id, name, args):
    return {"type": "assistant", "subagent_type": caller, "message": {"content": [{"type": "tool_use", "id": call_id, "name": name, "input": args}]}}


def result(call_id, text):
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": call_id, "content": text}]}}


EVENTS = [
    {"type": "system", "subtype": "init", "cwd": "/work"},
    call(None, "1", "Skill", {"skill": "harness-mlops:eval"}),
    call(None, "2", "Agent", {"subagent_type": "harness-mlops:referee"}),
    call("harness-mlops:referee", "3", "Read", {"file_path": "/work/outputs/main/intent.md"}),
    result("3", "3. total() skips None values."),
    call(None, "4", "Write", {"file_path": "/work/report.md", "content": "ready"}),
    {"type": "result", "num_turns": 4, "duration_ms": 2000, "permission_denials": [{"tool_name": "Bash"}]},
]


def test_a_run_lists_its_skills_agents_files_and_denied_calls():
    summary = read_traces.summarize(EVENTS, [], [])
    assert summary["skills"] == ["harness-mlops:eval"]
    assert summary["agents"] == {"harness-mlops:referee": 1}
    assert summary["read"] == ["outputs/main/intent.md"]
    assert summary["written"] == ["report.md"]
    assert summary["denied"] == ["Bash"]


def test_find_names_who_first_saw_the_text():
    summary = read_traces.summarize(EVENTS, [], ["skips None", "never there"])
    assert summary["found"] == {"skips None": "harness-mlops:referee, Read result", "never there": None}


def test_a_run_with_no_skill_reports_none():
    summary = read_traces.summarize(EVENTS[:1] + EVENTS[5:], [], [])
    assert summary["skills"] == [] and summary["agents"] == {}


def test_blocked_calls_leave_out_what_the_plugins_own_hooks_stopped():
    denials = [{"tool_name": "Read", "tool_use_id": "5"}, {"tool_name": "Bash", "tool_use_id": "6"}, {"tool_name": "Write", "tool_use_id": "7"}]
    events = [
        call(None, "5", "Read", {"file_path": "/tmp/e-1/config/projects/x/tool-results/a.txt"}), result("5", "File is in a directory that is denied"),
        call(None, "6", "Bash", {"command": "cat tests/test_a.py"}), result("6", "PreToolUse:Bash hook error: the tests are locked"),
        call(None, "7", "Write", {"file_path": "/home/.config/x.md"}), result("7", "Permission to use Write has been denied"),
        call(None, "8", "Bash", {"command": "databricks jobs list"}), result("8", "bash: databricks: command not found"),
        {"type": "result", "permission_denials": denials},
    ]
    assert read_traces.blocked(events) == {"databricks: command not found": 1, "Read of a saved tool output": 1, "Write denied": 1}
