---
paths:
  - "hooks/**"
---

# Hooks

A hook is a script that Claude Code runs at a set point, such as before a tool call. Claude can miss an instruction, so use a hook for a rule that has to apply every time. Hooks also record the trace.

| Decision | For |
|---|---|
| Deny | what the loop never does, such as a force push |
| Ask | what the user decides, such as a merge or a write to shared data |
| Approve | reads and writes in the plugin's two folders, and the reporter agent's post of the text `harness-evidence` wrote, on the user's own PR |

- One script covers one concern. Register it in `hooks/hooks.json` as `"${CLAUDE_PLUGIN_ROOT}/hooks/<name>.py"` with a timeout of 10.
- The docstring says what the hook denies, asks about, and approves, and what gets past it.
- The reason tells Claude what to do instead, such as "After a rebase or an amend, use `gh stack push`".
- Call `record_decision()` from `hooks/trace.py` before printing a deny or an ask. Import it inside `try` with a no-op fallback, so a broken trace can't stop a deny.
- A limit on one agent goes in `agent_tools.py`, and one on a GitHub MCP tool goes in `github.py`.
- `gh` is only for `gh stack`. The rest of GitHub goes through the MCP, so `trace.nt` has each call by name.
- A per-repo switch is a git config key, such as `harness-mlops.outputs`.

To try one from a shell, pipe it a call. A deny prints JSON, and a call it lets through has no output:

```bash
echo '{"tool_name":"Bash","tool_input":{"command":"git push --force origin main"},"cwd":"'"$PWD"'"}' | hooks/shared_data.py
```
