---
name: build
description: The Build stage of the harness loop. Use once the user has approved intent.md and eval.md for a branch, and again when Eval finds a fail the build caused. Writes build.md, builds test-first without pausing to ask, and sets up and maintains a stack of PRs with gh stack.
model: sonnet
---

# Build

Build runs in the `harness-mlops:builder` agent, which doesn't see this conversation.

## Steps

1. Start the `harness-mlops:builder` agent in the foreground and wait for its report. Put the worktree path, the branch, the base branch, the branch's folder, and the PR number once there is one in its prompt. When Eval sends work back, add each fail: the check, its output file, and the cause or finding.
2. Read the report and `build.md`. If the report has an `ACTION NEEDED:` line, start the reply to the user with that line.
3. Invoke the `harness-mlops:eval` skill without asking.

When a check fails because of the build, Eval comes back here. Repeat until no check fails because of the build, or Eval stops after 3 tries on one fail and asks the user. Change the build to fit the checks, never the checks to fit the build.
