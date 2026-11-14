# Permissions

Results are recorded and written up with `harness-evidence`. The reporter agent posts them with the GitHub MCP, and a hook allows only that text, and only on the user's own PRs. The user can allow the rest in `~/.claude/settings.json`, under `permissions.allow`:

```json
"Bash(harness-evidence:*)",
"mcp__github__get_me",
"mcp__github__pull_request_read",
"mcp__github__list_pull_requests",
"mcp__github__list_commits"
```
