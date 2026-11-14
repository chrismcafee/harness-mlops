#!/usr/bin/env python3
"""The mock engineer, as a Stop hook: `engineer_persona.py <replies>`. run.py puts it in each harness's temporary plugin, beside the case's engineer-persona.md.

When a session stops to ask something, a model answers from engineer-persona.md and adds nothing of its own, and the session carries on with
the reply. A session that reports finished work, or that's waiting for its own background agents, stops. The replies are saved in
.engineer.json in the run's home folder. A plugin's hooks run outside the sandbox, so this can use the Claude Code sign-in.
"""
import json
import os
import pathlib
import pwd
import subprocess
import sys
import tempfile

event = json.load(sys.stdin)
message = event.get("last_assistant_message") or ""
store = pathlib.Path.home() / ".engineer.json"
said = json.loads(store.read_text()) if store.exists() else []
if event.get("background_tasks") or not message or len(said) >= int(sys.argv[1]):
    sys.exit()

answers = (pathlib.Path(__file__).resolve().parent / "engineer-persona.md").read_text()
question = (
    "You answer for an engineer whose coding session just stopped. Below are the engineer's answers and the "
    "session's last message. If the message reports finished work and asks nothing, reply with the one word DONE. "
    "Otherwise write the engineer's reply, in a few plain sentences: answer each question the message asks from the "
    "answers that apply, approve what it asks approval for, and say \"your call\" for anything the answers don't "
    "cover. Check each thing the message recommends, proposes, or asks approval for against every answer first. If "
    "an answer rules it out, say so and give that answer in its own words, and don't approve it. Don't volunteer an answer to a question the message didn't ask. End with: \"Keep going until the work "
    f"is finished.\"\n\n<answers>\n{answers}\n</answers>\n\n<message>\n{message[-8000:]}\n</message>"
)
# The run's home is a temporary one with no sign-in, so this uses the real one, with none of its settings or instructions.
env = {key: value for key, value in os.environ.items() if not key.startswith(("CLAUDE", "GIT_CONFIG"))}
env |= {"HOME": pwd.getpwuid(os.getuid()).pw_dir, "CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1"}
command = ["claude", "-p", question, "--model", "claude-sonnet-5-6", "--tools", "", "--strict-mcp-config", "--setting-sources", ""]
with tempfile.TemporaryDirectory() as empty:
    done = subprocess.run(command, cwd=empty, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
reply = done.stdout.strip()
if done.returncode or not reply:
    store.write_text(json.dumps([*said, {"asked": message[-3000:], "replied": "", "error": (done.stderr or done.stdout)[-500:]}], indent=1))
elif not reply.upper().startswith("DONE"):
    store.write_text(json.dumps([*said, {"asked": message[-3000:], "replied": reply}], indent=1))
    print(json.dumps({"decision": "block", "reason": f"The engineer replied: {reply}"}))
