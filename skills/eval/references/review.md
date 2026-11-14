# Review

## Review the diff

Run the `harness-mlops:reviewer` agent once per PR, after the referee agent and before the PR is marked ready. Give it the worktree path, the branch, the branch's folder, and the base branch, which in a stack is the branch below. Don't give it `build.md` or an opinion on the diff.

Show the user its report as written, then:

- Blocker: fix it through `harness-mlops:build` and come back through Eval. The PR stays a draft.
- Note: fix it if it's small, or say in the eval report why it was left.
- A finding that looks wrong: leave it and say why. The user decides.
- A finding that contradicts an accepted fail: reopen the fail.

## Review comments

- Read `replies.md` before replying.
- Address comments from the review bots until none are left.
- List the open review threads when saying what's left before merge, since they can block it.
- If a comment questions an accepted fail or its cause, take it to the user with what was found. If the comment is right, rerun triage for that fail, then the referee agent. Never say on the PR that a fail was accepted.
- When a comment asks for information in the code, add the fact without who asked, the date, or the ticket.
