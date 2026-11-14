---
name: setup
description: Writes the user's config for the harness in ~/.config/harness-mlops/, such as who they are, their issue tracker, profiles, storage, and commands. Use when the user runs /harness-mlops:setup, after installing the plugin on a new computer, or when the folder has no files and the user agrees to set it up.
model: sonnet
---

# Setup

The harness reads the user's config from `~/.config/harness-mlops/`. It's outside the plugin's folder, so an update never replaces the files, and outside `~/.claude`, so Write and Edit work there in every permission mode. Each file is optional, and the stages work without it. `${CLAUDE_PLUGIN_ROOT}/config/` has an example of each file, named `<file>.example.md`. Take the format from an example, never the values.

1. List what's in `~/.config/harness-mlops/`. Leave a file that exists alone unless the user asks to redo it, and then show the diff before writing.
2. Look up what the computer already says, for each CLI that's installed. Read names only, never a token, key, or password.
   - `persona.md`: the user's name from `git config user.name`, and the sections of `~/.claude/CLAUDE.md` about the user and their comms.
   - `issue-tracker.md`: which tracker's MCP server is connected, from `claude mcp list`. Check there for GitHub too. The agents' tools name its server `github`, so say so if it's missing or has another name.
   - `infra.md`: profiles from `databricks auth profiles --skip-validate` and `aws configure list-profiles`, the account `gh stack` uses from `gh auth status`, and contexts from `kubectl config get-contexts -o name`.
   - `commands.md`: a sign-in command for each profile found.
3. Ask the user for the rest, one question at a time: their role and team, their comms rules and review bots, the tracker's project and how tickets and branches are named, the MLflow servers, which catalogs and buckets are theirs, and the deploy and dev job commands that work. Skip a file the user doesn't need.
4. Show each file in full, and write it after the user's OK. Never put a secret in one.
5. Leave `baselines.md` and `learnings.md` to the Eval stage, which creates them when there's first something to save.
