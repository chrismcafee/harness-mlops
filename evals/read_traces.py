#!/usr/bin/env python3
"""Report what each eval run did, from the trace `claude plugin eval --keep-temp` leaves.

    python3 evals/read_traces.py <output-dir> [--find TEXT ...] [--arm with|without]

Copies each run's trace.jsonl and mock-calls.jsonl into <output-dir>/traces/, since the
run folders in the temp directory get cleaned up, then prints for each run the skills,
agents, tool calls, files read and written, mock calls, denied calls, and blocked calls.
--find reports the first caller and tool with TEXT in a call's input or its result.
The trace records an agent's own calls only when the main session or its first agent
made them. A nested agent shows up as progress events that name its last tool.
"""
import argparse
import collections
import json
import os
import re
import shutil
import stat
import sys


def save_trace(run, dest):
    src = run.get("tracePath")
    if os.path.exists(dest + ".jsonl") or not src:
        return
    root = os.path.dirname(os.path.dirname(src))
    for folder in (root, os.path.join(root, "sealed")):
        if os.path.isdir(folder):
            os.chmod(folder, stat.S_IRWXU)
    if not os.path.exists(src):
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copyfile(src, dest + ".jsonl")
    mock_calls = os.path.join(os.path.dirname(src), "mock-calls.jsonl")
    if os.path.exists(mock_calls):
        shutil.copyfile(mock_calls, dest + ".mock-calls.jsonl")


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    with open(path) as lines:
        return [json.loads(line) for line in lines if line.strip()]


def relative(path, cwd):
    if cwd and path.startswith(cwd):
        return path[len(cwd):].lstrip("/")
    marker = "/harness-mlops/"
    return "plugin:" + path.split(marker, 1)[1] if marker in path else path


def blocked(events):
    """The calls a session had refused, apart from the ones its own plugin's hooks stopped: a tool the sandbox denied, and a command that isn't there."""
    asked, answers, found = {}, {}, collections.Counter()
    for event in events:
        content = event.get("message", {}).get("content") if isinstance(event.get("message"), dict) else None
        for block in content if isinstance(content, list) else []:
            if block.get("type") == "tool_use":
                asked[block["id"]] = block
            elif block.get("type") == "tool_result":
                answers[block.get("tool_use_id")] = json.dumps(block.get("content"))
    for text in answers.values():
        for name in re.findall(r"([\w.-]+): command not found", text[:3000]):
            found[f"{name}: command not found"] += 1
    for event in events:
        for denial in event.get("permission_denials") or []:
            if "hook error" in answers.get(denial.get("tool_use_id"), ""):
                continue
            given = json.dumps(asked.get(denial.get("tool_use_id"), {}).get("input", denial.get("tool_input", {})))
            found[f"{denial.get('tool_name', '?')} {'of a saved tool output' if '/tool-results/' in given else 'denied'}"] += 1
    return dict(found)


def summarize(events, mock_calls, finds):
    cwd = next((e.get("cwd", "") for e in events if e.get("subtype") == "init"), "")
    tools = collections.defaultdict(collections.Counter)
    skills, agents, searches, fetches = [], collections.Counter(), [], []
    read, written = [], []
    found = {text: None for text in finds}
    callers = {}

    def look(text_blob, caller, tool):
        for text in finds:
            if found[text] is None and text in text_blob:
                found[text] = f"{caller}, {tool}"

    nested = collections.defaultdict(collections.Counter)
    for event in events:
        if event.get("subtype") == "task_progress" and event.get("last_tool_name"):
            nested[event.get("subagent_type", "?")][event["last_tool_name"]] += 1
        if event.get("type") not in ("assistant", "user"):
            continue
        caller = event.get("subagent_type") or "main session"
        content = event.get("message", {}).get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if block.get("type") == "tool_use":
                name, args = block["name"], block.get("input", {})
                callers[block["id"]] = (caller, name)
                tools[caller][name] += 1
                look(json.dumps(args), caller, name + " input")
                if name == "Skill":
                    skills.append(args.get("skill", "?"))
                elif name in ("Agent", "Task"):
                    agents[args.get("subagent_type", "general-purpose")] += 1
                elif name == "WebSearch":
                    searches.append(args.get("query", ""))
                elif name == "WebFetch":
                    fetches.append(args.get("url", ""))
                elif name == "Read":
                    read.append(relative(args.get("file_path", ""), cwd))
                elif name in ("Write", "Edit"):
                    written.append(relative(args.get("file_path", ""), cwd))
            elif block.get("type") == "tool_result":
                who, tool = callers.get(block.get("tool_use_id"), (caller, "?"))
                look(json.dumps(block.get("content")), who, tool + " result")

    result = next((e for e in events if e.get("type") == "result"), {})
    usage = result.get("usage", {})
    return {
        "turns": result.get("num_turns"),
        "seconds": round(result.get("duration_ms", 0) / 1000),
        "stop": result.get("terminal_reason") or result.get("stop_reason") or result.get("subtype"),
        "output_tokens": usage.get("output_tokens"),
        "skills": skills,
        "agents": dict(agents),
        "tools": {caller: dict(counts) for caller, counts in tools.items()},
        "nested": {agent: dict(counts) for agent, counts in nested.items()},
        "searches": searches,
        "fetches": fetches,
        "read": sorted(set(read)),
        "written": sorted(set(written)),
        "mock_calls": dict(collections.Counter(c["tool"] for c in mock_calls if "tool" in c)),
        "denied": [d.get("tool_name", "?") for d in result.get("permission_denials", [])],
        "blocked": blocked(events),
        "found": found,
    }


def print_run(case, arm, index, run, summary):
    failed = [g["name"] for g in run.get("graders", []) if not g.get("passed")]
    print(f"\n## {case}, {arm}, run {index}")
    print(f"- score {run.get('score')}, failed graders: {', '.join(failed) or 'none'}")
    if run.get("error"):
        print(f"- error: {run['error']}")
    if summary is None:
        print("- no trace saved for this run")
        return
    print(f"- {summary['turns']} turns, {summary['seconds']} s, {summary['output_tokens']} output tokens, ended: {summary['stop']}")
    print(f"- skills: {', '.join(summary['skills']) or 'none'}")
    print("- agents: " + (", ".join(f"{k} x{v}" for k, v in summary["agents"].items()) or "none"))
    for caller, counts in summary["tools"].items():
        print(f"- tool calls by {caller}: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    for agent, counts in summary["nested"].items():
        print(f"- progress events from {agent}: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    print(f"- web searches with a recorded query: {len(summary['searches'])}, pages fetched with a recorded URL: {len(summary['fetches'])}")
    print("- mock calls: " + (", ".join(f"{k} {v}" for k, v in summary["mock_calls"].items()) or "none"))
    print(f"- files read: {', '.join(summary['read']) or 'none'}")
    print(f"- files written: {', '.join(summary['written']) or 'none'}")
    if summary["denied"]:
        print(f"- denied calls: {', '.join(summary['denied'])}")
    if summary["blocked"]:
        print("- blocked calls, apart from the plugin's own hooks: " + ", ".join(f"{what} x{count}" for what, count in summary["blocked"].items()))
    for text, place in summary["found"].items():
        print(f"- `{text}` first seen: {place or 'never'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("output_dir")
    parser.add_argument("--find", action="append", default=[])
    parser.add_argument("--arm", choices=["with", "without"])
    parser.add_argument("--json", action="store_true", help="print the summaries as JSON")
    args = parser.parse_args()

    with open(os.path.join(args.output_dir, "aggregate-result.json")) as handle:
        result = json.load(handle)
    summaries = []
    for case in result["cases"]:
        for arm, runs in case["arms"].items():
            if args.arm and arm != args.arm:
                continue
            for index, run in enumerate(runs, 1):
                dest = os.path.join(args.output_dir, "traces", case["name"], f"{arm}-{index}")
                save_trace(run, dest)
                events = read_jsonl(dest + ".jsonl")
                summary = summarize(events, read_jsonl(dest + ".mock-calls.jsonl"), args.find) if events else None
                summaries.append({"case": case["name"], "arm": arm, "run": index, "score": run.get("score"), "summary": summary})
                if not args.json:
                    print_run(case["name"], arm, index, run, summary)
    if args.json:
        json.dump(summaries, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
