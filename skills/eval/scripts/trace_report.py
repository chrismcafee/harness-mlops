#!/usr/bin/env python3
"""Summarize a repo's trace.nt: the tool calls and tokens of every session that ran in the repo.

    trace_report.py            print the summary for the repo the command runs in
    trace_report.py --branch b only what ran with branch b checked out; repeat it for a stack
    trace_report.py --json     print it as JSON

trace.nt is written by the plugin's trace hook as N-Triples: one activity per
tool call, and one usage node per model each time a turn ends.
"""
import argparse
import collections
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "hooks"))
from trace import outputs_root  # noqa: E402  hooks/trace.py, which shadows the standard trace module

EV = "urn:ev:"
PROV = "http://www.w3.org/ns/prov#"
TRIPLE = re.compile(r'^<([^>]*)> <([^>]*)> (?:<([^>]*)>|"((?:[^"\\]|\\.)*)"(?:\^\^<[^>]*>)?) \.$')
USAGE = [("inputTokens", "input_tokens"), ("outputTokens", "output_tokens"),
         ("cacheWriteTokens", "cache_creation_input_tokens"), ("cacheReadTokens", "cache_read_input_tokens")]


def trace_path():
    return os.path.join(outputs_root(os.getcwd()) or os.getcwd(), "trace.nt")


def load(path):
    """Return {subject: {predicate: value}} for every node in the file."""
    nodes = {}
    with open(path) as handle:
        for line in handle:
            match = TRIPLE.match(line.strip())
            if not match:
                continue
            subject, predicate, obj_iri, obj_literal = match.groups()
            value = urllib.parse.unquote(obj_iri) if obj_iri is not None else obj_literal.replace('\\"', '"').replace("\\\\", "\\")
            nodes.setdefault(subject, {})[predicate] = value
    return nodes


def agent(node):
    return node.get(PROV + "wasAssociatedWith", EV + "agent:main")[len(EV + "agent:"):]


def session(node):
    return node.get(EV + "session", "")[len(EV + "session:"):]


def when(node):
    return node.get(PROV + "startedAtTime", "")


def only(nodes, branches):
    """The nodes of some branches.

    A main-session usage node has the session's running total, which can include turns on another branch, so
    each one is reduced to what its own turn added. A turn counts for the branch checked out when it ended.
    """
    kept, before = {}, {}
    for subject, node in sorted(nodes.items(), key=lambda item: when(item[1])):
        added = node
        if subject.startswith(EV + "usage:") and agent(node) == "main":
            key = (session(node), node.get(EV + "model", "unknown"))
            total = {predicate: int(node.get(EV + predicate) or 0) for predicate, _ in USAGE}
            last = before.get(key, {})
            added = node | {EV + predicate: str(max(0, n - last.get(predicate, 0))) for predicate, n in total.items()} | {"added": "true"}
            before[key] = total
        if node.get(EV + "branch") in branches:
            kept[subject] = added
    return kept


def summarize(nodes):
    calls = [node for subject, node in nodes.items() if subject.startswith(EV + "call:")]
    usages = [node for subject, node in nodes.items() if subject.startswith(EV + "usage:")]
    decisions = [node for subject, node in nodes.items() if subject.startswith(EV + "decision:")]
    stopped = collections.Counter(
        (agent(n), n.get(EV + "tool", "unknown"), n.get(EV + "decision", "unknown"), n.get(EV + "reason", "")[:120])
        for n in decisions)

    by_tool = collections.Counter(node.get(EV + "tool", "unknown") for node in calls)
    by_agent = collections.Counter((agent(node), node.get(EV + "model", "unknown")) for node in calls)
    whole = collections.Counter(node.get(EV + "target") for node in calls if node.get(EV + "wholeFile") == "true")
    outcomes = collections.Counter(node.get(EV + "outcome", "ok") for node in calls)
    failures = [{"agent": agent(node), "tool": node.get(EV + "tool", "unknown"), "outcome": node[EV + "outcome"],
                 "target": node.get(EV + "target", ""), "error": node.get(EV + "error", "")}
                for node in sorted(calls, key=when) if node.get(EV + "outcome")]

    # A main-session usage node has the session's running total for one model, so the latest per session and
    # model is its total, unless only() reduced it to one turn. An agent's node is written once, when that agent stops, with that run's total.
    latest, runs = {}, []
    for node in sorted(usages, key=when):
        if agent(node) == "main" and "added" not in node:
            latest[(session(node), node.get(EV + "model", "unknown"))] = node
        else:
            runs.append(node)
    tokens = {}
    for node in list(latest.values()) + runs:
        key = "%s | %s" % (agent(node), node.get(EV + "model", "unknown"))
        bucket = tokens.setdefault(key, {name: 0 for _, name in USAGE})
        for predicate, name in USAGE:
            bucket[name] += int(node.get(EV + predicate) or 0)

    times = [when(node) for node in calls + usages + decisions if when(node)]
    return {
        "first": min(times) if times else None,
        "last": max(times) if times else None,
        "sessions": len({session(node) for node in calls + usages if session(node)}),
        "tool_calls": len(calls),
        "by_tool": dict(by_tool.most_common()),
        "by_agent": [{"agent": name, "model": model, "tool_calls": count} for (name, model), count in by_agent.most_common()],
        "outcomes": dict(outcomes.most_common()),
        "failures": failures,
        "whole_file_reads": dict(whole.most_common(10)),
        "decisions": [{"agent": a, "tool": t, "decision": d, "reason": r, "count": c}
                      for (a, t, d, r), c in stopped.most_common()],
        "tokens": tokens,
    }


def render(summary):
    out = ["%d tool calls in %d sessions, %s to %s." % (summary["tool_calls"], summary["sessions"], summary["first"], summary["last"]), ""]
    if summary["by_tool"]:
        out += ["| Tool | Calls |", "|---|---|"] + ["| %s | %d |" % pair for pair in summary["by_tool"].items()] + [""]
        out += ["| Agent | Model | Tool calls |", "|---|---|---|"]
        out += ["| %s | %s | %d |" % (row["agent"], row["model"], row["tool_calls"]) for row in summary["by_agent"]] + [""]
    if summary["tokens"]:
        out += ["| Agent | Model | Input | Output | Cache write | Cache read |", "|---|---|---|---|---|---|"]
        out += ["| %s | %d | %d | %d | %d |" % ((key,) + tuple(usage[name] for _, name in USAGE)) for key, usage in summary["tokens"].items()] + [""]
    if summary["failures"]:
        counts = ", ".join("%d %s" % (n, name) for name, n in summary["outcomes"].items() if name != "ok")
        out += ["Calls that failed or that auto mode denied: %s. The first 20:" % counts, ""]
        out += ["| Agent | Tool | Outcome | Target | Error |", "|---|---|---|---|---|"]
        out += ["| %s | %s | %s | %s | %s |" % (row["agent"], row["tool"], row["outcome"], row["target"],
                                            row["error"].replace("|", "\\|")) for row in summary["failures"][:20]] + [""]
    if summary["decisions"]:
        out += ["Calls a hook denied or asked about:", "", "| Agent | Tool | Decision | Reason | Count |", "|---|---|---|---|---|"]
        out += ["| %s | %s | %s | %s | %d |" % (row["agent"], row["tool"], row["decision"], row["reason"].replace("|", "/"), row["count"])
                for row in summary["decisions"]] + [""]
    if summary["whole_file_reads"]:
        out += ["Files read whole, most often first:", ""] + ["- %s (%d)" % pair for pair in summary["whole_file_reads"].items()]
    return "\n".join(out).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", action="store_true", help="print the summary as JSON")
    parser.add_argument("--branch", action="append", metavar="BRANCH", help="only the calls and tokens of this branch; repeat it for several")
    parser.add_argument("--file", help="the trace file (default: trace.nt in the repo's outputs folder)")
    args = parser.parse_args()
    path = args.file or trace_path()
    if not os.path.exists(path):
        sys.exit("No trace at %s. The trace hook writes it once a session runs a tool in this repo." % path)
    nodes = load(path)
    if args.branch:
        nodes = only(nodes, args.branch)
        if not nodes:
            sys.exit("Nothing in %s is on %s. Calls made while another branch was checked out are under that branch." % (path, " or ".join(args.branch)))
    summary = summarize(nodes)
    print(json.dumps(summary, indent=2) if args.json else render(summary), end="" if not args.json else "\n")


if __name__ == "__main__":
    main()
