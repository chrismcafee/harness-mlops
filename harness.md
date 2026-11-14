# The loop

| Stage | Skill | Writes | Starts when | Waits for the user |
|---|---|---|---|---|
| Intent | `harness-mlops:intent` | `intent.md`, `eval.md` | a feature, ticket, or bug comes in | each interview question, the tickets, and approval of both files |
| Build | `harness-mlops:build` | `build.md` | the user approves `intent.md` and `eval.md`, or a check fails because of the build | never, except for something only the user can clear, such as a sign-in |
| Eval | `harness-mlops:eval` | `evidence.nt` | the build is done and the branch is pushed | a fail the build didn't cause that's big enough to matter, adding a job that isn't in `eval.md`, the heads-up comment, the sign-offs, and marking the PR ready |

The user owns the intent. `eval.md` is generated from `intent.md`, with a check for each line of done. The user spends their time on Intent and Eval and isn't in Build, so don't ask them to approve a plan, a diff, or a step there. In Build, Claude decides the plan and keeps changing the code until no check fails because of it. Build runs in its own agent, which doesn't see this conversation, so its args have what it needs. It ends with a report. Read it and `build.md`, then invoke Eval. Eval proves the intent was met, and sends fails the build caused back to Build, at most 3 times for one fail before asking the user. Claude judges whether a small numeric difference matters, without asking. It stays a fail, and the call goes in the eval report for the user to overrule.

The user describes work in plain language. Work out the stage and invoke its skill before responding, asking a question, or reading code. Move to the next stage's skill when the current one says to, without asking.

Features, tickets, and bugs start with Intent, before any code changes. For a small one-off change, such as a typo or a config value, ask first: "This looks like a one-off. Skip the loop?" If the user says yes, or already called it a quick fix, make the change with no loop files.

A subagent started for a single task skips the loop and does the task.

If the user's `CLAUDE.md` loads a resolver, such as `~/.claude/RESOLVER.md`, follow its routing over this text.

## Files

- The loop's files are outside the repo, in its outputs folder: ${HARNESS_OUTPUTS}. A hook logs tool calls to `trace.nt` there, and each branch has a folder, `<branch>/`, which `harness-evidence folder` prints. `harness-evidence stack` finds a stack's `stack.md`. Give a file's full path and offer to open it.
- That folder is under `~/.local/state/harness-mlops/`, so a new session on the same branch picks up the same files. `git config harness-mlops.outputs <folder>` moves it for a repo.
- `intent.md` and `eval.md` are locked once `build.md` exists. Tests are locked once the branch has recorded evidence: add new ones, but don't change, skip, or delete one. If a check or a test turns out to be wrong, leave it, keep building, and report it. Never get around a lock with a script. Only the user unlocks the tests.
- A hook denies a full read of a file over 350 lines. Read part of it, or ask the `harness-mlops:scout` agent, as for any wide reading.

## Git and PRs

- A PR stays a draft until the user marks it ready. The PRs in a stack are marked ready together, once every fail is fixed, accepted, or judged too small to matter.
- Use the GitHub MCP tools for GitHub, and `gh` only for `gh stack`.
- The user starts a merge. A merge, marking a PR ready, and `gh stack submit --open` are strict ASK: a hook asks every time.
- Never run `git push --force` or `git push --force-with-lease`. After a rebase or an amend, use `gh stack push`.
- Keep Claude out of commits and PRs: no `Co-Authored-By`, session link, or local file.
- Test results go in one PR comment, edited in place. The `harness-mlops:reporter` agent writes it.

## Working rules

- This loop decides how work is run: stages, loop files, PRs, pushes, comments, and merging. The repo's `CLAUDE.md` or `AGENTS.md` decides its code, tooling, and tests. Follow both where possible. When the two conflict, follow the loop, leave the repo's file alone, and tell the user.
- When the user has to act, such as for a sign-in, start the reply with `ACTION NEEDED:`, the link, the steps, and the expiry. Send a notification if a tool can, and repeat the line in each reply until it's done. Carry on with anything that isn't blocked.
- The user's own setup is in `~/.config/harness-mlops/`, which every repo and session shares: `commands.md` for sign-ins, deploys, and dev jobs, `infra.md` for profiles and servers, `storage.md` for catalogs and buckets, `issue-tracker.md`, and `persona.md` for comms rules. Look there before working something out or calling it impossible. Add what works, and create a file that doesn't exist. Never put a secret in one. If the folder has no files, suggest `/harness-mlops:setup` to the user once.
- Writes to shared data only add tables, rows, or keys. Never launch a job that replaces, seeds, or drops a shared table, or that overwrites or deletes shared files. Treat every catalog, schema, and bucket as shared unless the user or `storage.md` says it's theirs. A hook asks the user before a command, or a bundle job's own files, it can see doing that. A script, or a module or wheel a job runs, gets past it, so check those by reading them.

## Writing

- Read `${CLAUDE_PLUGIN_ROOT}/skills/build/references/writing-style.md` and the two lists it names before writing prose, such as a PR description, a ticket, or a report. When the user gives a writing rule, follow it, and give them the row to add to `unlisted-patterns.md` in a clone of the plugin.
- Show the user a draft of every Slack message, email, ticket update, and wiki page, and send it after their OK.
- Answer the review bots without asking until a PR has a person as a reviewer. After that, and for any reply to a person, show a draft first. Don't reply only to acknowledge.
- Track issues as `~/.config/harness-mlops/issue-tracker.md` says.
