"""Run a hook's script the way Claude Code does, with the call as JSON on stdin, and read its decision: deny, ask, allow, or None."""
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOKS = os.path.join(ROOT, "hooks")


def run(hook, repo, tool, tool_input, agent=None, event="PreToolUse"):
    """The hook's output for one call, as parsed JSON, or None when it prints nothing."""
    call = {"hook_event_name": event, "tool_name": tool, "tool_input": tool_input, "cwd": str(repo), "session_id": "test"}
    if agent:
        call.update(agent_type="harness-mlops:" + agent, agent_id="a1")
    env = dict(os.environ, CLAUDE_PLUGIN_ROOT=ROOT, HARNESS_MLOPS_CONFIG=str(repo.parent / "config"), HARNESS_MLOPS_STATE=str(repo.parent / "state"))
    done = subprocess.run([os.path.join(HOOKS, hook)], input=json.dumps(call), capture_output=True, text=True, env=env, cwd=str(repo))
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout) if done.stdout.strip() else None


def decision(*args, **kwargs):
    out = run(*args, **kwargs)
    return out["hookSpecificOutput"]["permissionDecision"] if out else None


def bash(hook, repo, command, agent=None):
    return decision(hook, repo, "Bash", {"command": command}, agent=agent)
