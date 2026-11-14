#!/usr/bin/env python3
"""Put harness.md into a session's context when it starts, with the plugin's folder and the repo's outputs folder filled in."""
import json
import os
import sys

from trace import make_outputs, outputs_root, outputs_top  # hooks/trace.py, next to this file

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    cwd = json.load(sys.stdin).get("cwd") or os.getcwd()
except ValueError:
    cwd = os.getcwd()
outputs = outputs_root(cwd)
if outputs:
    try:
        make_outputs(outputs)
    except OSError:
        pass
    here = "`%s/`" % outputs
else:
    here = "`%s/<repo>/` once the session is in a git repo" % outputs_top()
with open(os.path.join(root, "harness.md")) as handle:
    loop = handle.read().strip()
for name, value in (("CLAUDE_PLUGIN_ROOT", root), ("HARNESS_OUTPUTS", here)):
    loop = loop.replace("${%s}" % name, value)
json.dump({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": loop}}, sys.stdout)
