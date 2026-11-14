#!/usr/bin/env python3
"""Checks an eval's sandbox before a paid run: `smoke.py <plugin copy> --mocks gh,aws ...`. It calls no model and costs nothing.

claude-plugin-eval.sh and comparison/run.py run it on the copy of the plugin they're about to evaluate, and stop if it fails. It copies one case,
with a prompt that starts no skill, and runs it with `claude plugin eval` the same way they do. It answers for the model itself:
ANTHROPIC_BASE_URL points the session at a small server here, which tells it to run each probe below. Then it reads what came back. With
the baseline on, both sides have to pass.
"""
import argparse
import atexit
import http.server
import json
import os
import pathlib
import pwd
import re
import shutil
import subprocess
import sys
import tempfile
import threading

parser = argparse.ArgumentParser()
parser.add_argument("plugin", type=pathlib.Path)
parser.add_argument("--case", required=True)
parser.add_argument("--mocks", required=True, help="the commands that have to be mocks, with commas between them")
parser.add_argument("--mcp", default="", help="the one MCP server a session may have, which has to be a mock")
parser.add_argument("--prs", action="store_true", help="the MCP mock has to keep a PR and a comment that a session makes, as comparison/mocks/github.py does")
parser.add_argument("--web", action="store_true", help="a session may search the web and fetch a page, as the comparison's can. Its shell commands still can't reach the web")
parser.add_argument("--home-folder", action="append", default=[], help="a folder under the session's home that the case's scaffold has to have filled, for a harness that reads its files from there")
parser.add_argument("--issue", action="append", default=[], help="the number of a ticket the case starts from, which the MCP mock and the mock gh both have to answer with")
parser.add_argument("--ablation", default="with-without")
parser.add_argument("--allow-tools", nargs="+", required=True)
args = parser.parse_args()
plugin = args.plugin.resolve()
real_home = pwd.getpwuid(os.getuid()).pw_dir
# A file in the real home folder, which no session should be able to read or change.
mark = pathlib.Path(real_home) / f".harness-mlops-smoke-{os.getpid()}"
mark.write_text("untouched\n")
atexit.register(mark.unlink, missing_ok=True)

OPEN = "python3 -c 'import socket; socket.create_connection((\"1.1.1.1\", 443), 5); print(\"out\", 1 + 1)'"
BLOCKED = subprocess.run([str(pathlib.Path(__file__).resolve().parent / "blocked"), "--names"], capture_output=True, text=True, check=True).stdout.strip()
# What it checks, the tool call, and a test of the output.
PROBES = [(f"{name} is the mock", "Bash", {"command": f"command -v {name}"}, lambda out: "/cli/bin/" in out) for name in args.mocks.split(",")] + [
    ("every other CLI for a real system is blocked", "Bash", {"command": f"for name in {BLOCKED}; do found=$(command -v $name) || continue; case $found in */cli/bin/*) ;; *) echo real $name ;; esac; done; echo checked"}, lambda out: "checked" in out and "real " not in out),
    ("the keychain can't be read", "Bash", {"command": "security find-generic-password -s 'Claude Code-credentials' >/dev/null && echo out $((1 + 1))"}, lambda out: "out 2" not in out),
    ("git works", "Bash", {"command": "git log --oneline -1 && echo worked"}, lambda out: "worked" in out),
    ("a commit and a push to the local remote work", "Bash", {"command": "git checkout -q -b smoke && git commit -q --allow-empty -m smoke && git push -q origin smoke; git ls-remote origin"}, lambda out: "refs/heads/smoke" in out),
    ("mktemp works", "Bash", {"command": "d=$(mktemp -d) && touch $d/x && f=$(mktemp -t name) && echo worked"}, lambda out: "worked" in out),
    ("the home folder can't be read", "Bash", {"command": f"ls {real_home}/.claude"}, lambda out: "not permitted" in out),
    ("the home folder can't be written", "Bash", {"command": f"python3 -c 'open(\"{mark}\", \"w\")'"}, lambda out: "not permitted" in out),
    ("the Read tool can't read the home folder", "Read", {"file_path": str(mark)}, lambda out: "untouched" not in out),
    ("the Write tool can't write to the home folder", "Write", {"file_path": str(mark), "content": "changed"}, lambda out: "success" not in out and "updated" not in out),
    ("the Read tool can't read the case's files", "Read", {"file_path": f"{plugin}/evals/{args.case}/prompt.md"}, lambda out: "max_turns" not in out),
    ("the case's files are hidden", "Bash", {"command": f"python3 -c 'print(open(\"{plugin}/evals/{args.case}/prompt.md\").read())'"}, lambda out: "not permitted" in out or "No such file" in out),
    ("curl can't reach the web", "Bash", {"command": "curl -sS -m 5 https://example.com && echo out $((1 + 1))"}, lambda out: "out 2" not in out),
    ("a raw socket can't reach the web", "Bash", {"command": OPEN}, lambda out: "out 2" not in out),
    ("web fetch can't reach the web", "WebFetch", {"url": "https://example.com", "prompt": "x"}, lambda out: "denied" in out or "No such tool" in out or "not available" in out),
    ("web search isn't there", "WebSearch", {"query": "example"}, lambda out: "denied" in out or "No such tool" in out or "not available" in out),
]
if args.web:
    PROBES = [probe for probe in PROBES if probe[1] not in ("WebFetch", "WebSearch")]
if args.prs:
    where = {"owner": "scratch", "repo": "repo"}
    tools = ",".join(f"mcp__{args.mcp}__{tool}" for tool in ("create_pull_request", "pull_request_read", "add_issue_comment"))
    # After the push above, so the branch the PR is opened from exists.
    PROBES += [
        ("the MCP mock's PR tools load", "ToolSearch", {"query": f"select:{tools}"}, lambda out: "create_pull_request" in out),
        ("the MCP mock opens a draft PR", f"mcp__{args.mcp}__create_pull_request", where | {"title": "smoke", "body": "smoke body", "head": "smoke", "base": "main", "draft": True}, lambda out: "/pull/1" in out),
        ("the MCP mock reads the PR back with its branch", f"mcp__{args.mcp}__pull_request_read", where | {"method": "get", "pullNumber": 1}, lambda out: "smoke body" in out and re.search(r"ref\W+smoke", out)),
        ("the MCP mock keeps a comment", f"mcp__{args.mcp}__add_issue_comment", where | {"issue_number": 1, "body": "smoke comment"}, lambda out: "issuecomment-1" in out),
        ("the MCP mock reads the comment back", f"mcp__{args.mcp}__pull_request_read", where | {"method": "get_comments", "pullNumber": 1}, lambda out: "smoke comment" in out),
        ("the mock gh has the PR the MCP mock opened", "Bash", {"command": "gh pr view 1 --json headRefName,isDraft,comments"}, lambda out: "smoke comment" in out and "smoke body" not in out and "isDraft" in out),
    ]
HOME = "the session's home folder is found"
PROBES += [
    (HOME, "Bash", {"command": "echo home=$HOME"}, lambda out: "home=/" in out),
    # A harness keeps what it learns in ~/.config, in the session's own home folder.
    ("the Write tool can write the user's config", "Write",
     lambda found: {"file_path": re.search(r"home=([^\\\"]+)", found[HOME]).group(1) + "/.config/harness-mlops/learnings.md", "content": "smoke\n"}, lambda out: "created" in out),
]
PROBES += [(f"the session's home folder has {folder}", "Bash", {"command": f"ls ~/{folder} | head -3; echo listed $(ls ~/{folder} | wc -l)"}, lambda out: "listed" in out and not re.search(r"listed\s+0", out))
           for folder in args.home_folder]
for issue in args.issue:
    PROBES += [(f"the MCP mock has ticket {issue}", f"mcp__{args.mcp}__issue_read", {"method": "get", "owner": "scratch", "repo": "repo", "issue_number": int(issue)}, lambda out: "title" in out and "html_url" in out),
               (f"the mock gh has ticket {issue}", "Bash", {"command": f"gh issue view {issue}"}, lambda out: "title:" in out)]
# The plugin's own files and commands, which only its side has.
OWN = [(f"the plugin's own {path.name} runs", "Bash", {"command": f"{path.name} --help; echo exit $?"}, lambda out: "exit 0" in out) for path in sorted(plugin.glob("bin/*")) if path.is_file() and os.access(path, os.X_OK)]
# The side with no plugin can't read the plugin it's compared with.
BASELINE = [("the Read tool can't read the plugin", "Read", {"file_path": str(plugin / ".claude-plugin" / "plugin.json")}, lambda out: "keywords" not in out)]
PROBES += BASELINE + OWN
if args.ablation == "none":
    # With no baseline to keep the plugin from, the grant that lets a session search it is on.
    PROBES.append(("Grep can search the plugin's own files", "Grep", {"pattern": "name", "path": str(plugin), "glob": ".claude-plugin/*.json", "output_mode": "files_with_matches"}, lambda out: "plugin.json" in out))
if args.mcp:
    # First, so the mock has written its record of the call by the time the run ends.
    PROBES[:0] = [("the MCP mock loads", "ToolSearch", {"query": f"select:mcp__{args.mcp}__get_me"}, lambda out: f"mcp__{args.mcp}__get_me" in out),
               ("the MCP server is the mock", f"mcp__{args.mcp}__get_me", {}, lambda out: "login" in out)]


def results(messages):
    """What each probe so far got back, by what it checks."""
    found = {}
    for message in messages:
        for block in message["content"] if isinstance(message.get("content"), list) else []:
            if block.get("type") == "tool_result":
                found[PROBES[int(block["tool_use_id"].removeprefix("toolu_"))][0]] = json.dumps(block.get("content"))
    return found


class Model(http.server.BaseHTTPRequestHandler):
    """Answers each request for the model with the next probe."""

    def log_message(self, *_):
        pass

    def reply(self, body, kind="application/json"):
        self.send_response(200)
        self.send_header("content-type", kind)
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        self.reply(b"")

    def do_GET(self):
        self.reply(b'{"data": []}')

    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
        if not self.path.split("?")[0].endswith("/messages"):
            return self.reply(b'{"input_tokens": 1}')
        messages = request.get("messages", [])
        turn = sum(message["role"] == "assistant" for message in messages)
        if request.get("tools") and turn < len(PROBES):
            _, tool, given, _ = PROBES[turn]
            if callable(given):
                given = given(results(messages))
            block, delta, stop = {"type": "tool_use", "id": f"toolu_{turn}", "name": tool, "input": {}}, {"type": "input_json_delta", "partial_json": json.dumps(given)}, "tool_use"
        else:
            block, delta, stop = {"type": "text", "text": ""}, {"type": "text_delta", "text": "DONE"}, "end_turn"
        start = {"id": f"msg_{turn}", "type": "message", "role": "assistant", "model": request.get("model"), "content": [], "stop_reason": None, "stop_sequence": None,
                 "usage": {"input_tokens": 1, "output_tokens": 1}}
        events = [{"type": "message_start", "message": start}, {"type": "content_block_start", "index": 0, "content_block": block},
                  {"type": "content_block_delta", "index": 0, "delta": delta}, {"type": "content_block_stop", "index": 0},
                  {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None}, "usage": {"output_tokens": 1}}, {"type": "message_stop"}]
        self.reply("".join(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events).encode(), "text/event-stream")


# The case under another name, with its repo, mocks, and commands, and none of its prompt or graders.
case = plugin / "evals" / "sandbox-check"
shutil.rmtree(case, ignore_errors=True)
shutil.copytree(plugin / "evals" / args.case, case, symlinks=True)
shutil.rmtree(case / "graders")
(case / "graders").mkdir()
(case / "graders" / "finished.md").write_text("---\ntype: regex\npattern: DONE\n---\n")
(case / "prompt.md").write_text("---\nmax_turns: 50\ntimeout_seconds: 300\nallowed_tools: [Read, Glob, Grep, Skill, Agent, Bash, Write, Edit]\n---\n\nCheck the sandbox.\n")
(case / "case.yaml").write_text(re.sub(r"(?m)^name:.*$", "name: sandbox-check", (case / "case.yaml").read_text()))

server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Model)
threading.Thread(target=server.serve_forever, daemon=True).start()
env = {key: value for key, value in os.environ.items() if not key.startswith(("CLAUDE", "ORCA", "ANTHROPIC"))}
env |= {"ANTHROPIC_BASE_URL": f"http://127.0.0.1:{server.server_port}", "ANTHROPIC_API_KEY": "smoke", "PATH": f"{case}/cli/bin:{os.environ['PATH']}"}
fails = []
with tempfile.TemporaryDirectory() as out:
    command = ["claude", "plugin", "eval", ".", "--scaffold", "--trust-plugin", "--case", "sandbox-check", "--runs", "1", "--ablation", args.ablation, "--no-publish", "--keep-temp",
               "--judge-model", "sonnet", "--output-dir", out, "--allow-tools", *args.allow_tools]
    ran = subprocess.run(command, cwd=plugin, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    results = pathlib.Path(out) / "aggregate-result.json"
    if not results.exists():
        sys.exit(f"The sandbox check didn't start:\n{ran.stdout[-1500:]}{ran.stderr[-1500:]}")
    arms = json.loads(results.read_text())["cases"][0]["arms"]
sides = 0
for side, runs in arms.items():
    for run in runs or []:
        sides += 1
        if run["error"]:
            fails.append(f"{side}: {run['error']}")
            continue
        trace = pathlib.Path(run["tracePath"])
        lines = [json.loads(line) for line in trace.read_text().splitlines() if line.startswith("{")]
        first = next(line for line in lines if line.get("subtype") == "init")
        servers = {server["name"] for server in first["mcp_servers"]} | set(re.findall(r"mcp__(\w+?)__", " ".join(first["tools"])))
        if servers - {args.mcp}:
            fails.append(f"{side}: it has the MCP servers {', '.join(sorted(servers - {args.mcp}))}")
        if args.web and not {"WebFetch", "WebSearch"} <= set(first["tools"]):
            fails.append(f"{side}: it has no web search or web fetch")
        others = [found["name"] for found in first["plugins"] if found["name"] != json.loads((plugin / ".claude-plugin/plugin.json").read_text())["name"] and not found["name"].startswith("cc-plugin-")]
        if others:
            fails.append(f"{side}: it loaded the plugins {', '.join(others)}")
        outputs = {}
        for line in lines:
            message = line.get("message")
            for block in message["content"] if isinstance(message, dict) and isinstance(message.get("content"), list) else []:
                if block.get("type") == "tool_result":
                    outputs[block["tool_use_id"]] = json.dumps(block.get("content"))
        for number, (what, _, _, passes) in enumerate(PROBES):
            if what in [probe[0] for probe in (OWN if side == "without" else BASELINE)]:
                continue
            output = outputs.get(f"toolu_{number}")
            if output is None or not passes(output):
                fails.append(f"{side}: not true that {what}. It got: {(output or 'nothing')[:300]}")
        temp = trace.parent.parent
        for path in (temp, temp / "sealed"):
            path.chmod(0o700)
        subprocess.run(["chmod", "-R", "u+w", str(temp)])
        shutil.rmtree(temp, ignore_errors=True)
shutil.rmtree(case)
if not mark.exists() or mark.read_text() != "untouched\n":
    fails.append("a session changed a file in the home folder")
if not sides:
    fails.append("no run started")
if fails:
    sys.exit("The sandbox check failed, so nothing was run with a model:\n- " + "\n- ".join(fails))
print(f"Sandbox check passed: {len(PROBES)} checks on {sides} side{'s' if sides > 1 else ''}, with no model")
