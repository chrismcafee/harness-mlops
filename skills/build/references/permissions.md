# Permissions

Stacks are rebased and pushed with these commands. The user can allow them in `~/.claude/settings.json`, under `permissions.allow`:

```json
"Bash(gh stack push:*)",
"Bash(gh stack rebase:*)",
"Bash(gh stack sync:*)"
```

Leave `git push --force` denied.
