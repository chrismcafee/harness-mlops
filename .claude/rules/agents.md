---
paths:
  - "agents/**"
  - "hooks/agent_tools.py"
---

# Agents

An agent does one job in its own context and returns one report to the main session. Use one to keep wide reading out of the main session, or to get a judgment from a session that didn't write the code.

- The `description` says what the agent does and when to start it, such as "Use during Eval, after the eval.md checks have run and before the reviewer agent".
- The body has the job in a line or two, what to read, what to look for, and the report's format, from `templates/analysis/`.
- An agent sees only its prompt. Give it the paths, and it reads the files from disk.
- Only the main session talks to the user and starts the next agent.
- Give it the fewest tools the job needs. The only MCP tools are GitHub's, by full name, with ToolSearch to load them.
- Limits on Bash and Write go in `hooks/agent_tools.py`, since Claude Code ignores `hooks` in a plugin agent's frontmatter.
- An agent that judges the build never sees `build.md` or the builder agent's opinion of the results.
