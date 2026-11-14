# Setup

## Install

From the marketplace:

```bash
claude plugin marketplace add chrismcafee/harness-mlops
claude plugin install harness-mlops@harness-mlops-dev
```

From a local clone, to edit the harness:

```bash
git clone git@github.com:chrismcafee/harness-mlops.git
claude plugin marketplace add ./harness-mlops
claude plugin install harness-mlops@harness-mlops-dev
```

Then start `claude` and run `/harness-mlops:setup`.

Both installs use the marketplace name `harness-mlops-dev`, and Claude Code registers one marketplace per name. To switch, run `claude plugin marketplace remove harness-mlops-dev`, which also uninstalls its plugins, then add and install from the other source. The config and the outputs stay.

## Update

From the marketplace:

```bash
claude plugin marketplace update harness-mlops-dev
claude plugin update harness-mlops@harness-mlops-dev
```

From a local clone:

```bash
git -C harness-mlops pull
```

A new session or `/reload-plugins` loads the update. Claude Code loads a clone install in place, so an edit applies the same way.

The plugin sets no `version`, so every push to `main` is an update. Auto-update is off by default. Turn it on for `harness-mlops-dev` in `/plugin`, on the Marketplaces tab.

## Run the checks

With Docker running, [act](https://github.com/nektos/act) runs the CI workflow, `.github/workflows/ci.yml`, on the software engineer's computer:

```bash
brew install act
act workflow_dispatch -P ubuntu-latest=catthehacker/ubuntu:act-latest
```

## GitHub

The harness reads and writes PRs with the [GitHub MCP server](https://github.com/github/github-mcp-server). Connect it under the name `github`, since the agents' tool lists use that name, and check it with `claude mcp list`. The builder agent also looks up library docs with the [context7 MCP server](https://github.com/upstash/context7) when it's connected under the name `context7`, and searches the web when it isn't. `gh` is only for stacks, with `gh stack`, which the MCP server has no tools for.

## User config

`/harness-mlops:setup` writes the software engineer's files in `~/.config/harness-mlops/`. The skill looks up what's already on the computer, such as the CLI profiles and which tracker is connected, asks for the rest one question at a time, and shows each file before writing it. The harness works without any of the files, and every file can be edited. There's an example of each in [`config/`](../config/). A plugin update doesn't change the folder, and uninstalling the plugin leaves it.

- `persona.md`: the software engineer's role, their comms rules, and the review bots to answer
- `issue-tracker.md`: Linear or Jira, the project, and how tickets and branches are named
- `infra.md`: CLI profiles and MLflow servers
- `storage.md`: which catalogs, schemas, and buckets are shared and which are the software engineer's
- `commands.md`: the sign-in, deploy, and dev job commands that work. Eval adds new ones
- `baselines.md` and `learnings.md`: Eval creates these when there's first something to save

The writing style ships with the plugin, in `writing-style.md`, with the AI wording to leave out in `tropes.md` and `unlisted-patterns.md`, all in [`skills/build/references/`](../skills/build/references/). To change one, edit it in a clone.

## Outputs folder

The loop's files are saved outside the repos, in `~/.local/state/harness-mlops/outputs/`. To save a repo's outputs somewhere else, name a folder in its git config:

```bash
git config harness-mlops.outputs ~/harness-outputs/pipelines
```

A relative path is taken from the main checkout. A folder inside the repo needs its own line in `.git/info/exclude`.

## Worktrees

A new worktree starts with only the files git tracks, so `.env` and `.claude/settings.local.json` stay in the worktree they were written in. For a worktree Claude Code creates, a `.worktreeinclude` file in the repo's root names the gitignored files to copy in.

## Permission prompts

To skip the prompts for the harness's own commands, allow these in `~/.claude/settings.json`:

```json
{
  "permissions": {
    "allow": [
      "Bash(harness-evidence:*)",
      "mcp__github__get_me",
      "mcp__github__pull_request_read",
      "mcp__github__list_pull_requests",
      "mcp__github__list_commits",
      "Bash(gh stack push:*)",
      "Bash(gh stack rebase:*)",
      "Bash(gh stack sync:*)"
    ]
  }
}
```

A merge, marking a PR ready, and a command that deletes shared data still ask, since a hook decides those.

## Resolver rows

A resolver is a routing table in `~/.claude/RESOLVER.md`, loaded with the line `@~/.claude/RESOLVER.md` in `~/.claude/CLAUDE.md`, that tells Claude which plugin a piece of work goes to. The harness follows it over its own routing. For example:

| Work | Use |
|---|---|
| A feature, ticket, or bug | The harness-mlops loop: `harness-mlops:intent`, then its build and eval |
| A change to a personal repo | The change itself, with no harness-mlops loop |
