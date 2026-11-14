# Review replies

## Approval

- A reply to a person always needs the user's OK.
- Once a person is a reviewer, replies to bots need it too. Check with the GitHub MCP tool `pull_request_read`: `requested_reviewers` from the method `get`, and `get_reviews` for people who already reviewed.
- Before that, answer the review bots named in the user's `persona.md` without asking.
- Show each draft under the comment it answers.

## Writing

- Check the claim against the code and git history first. Tell the user which comments were right and what each fix reruns. A fix low in a stack reruns CI on every PR above it.
- Use the template that `SKILL.md` names.
- Reply only when it tells the reviewer something.
- If it's fixed, reply to a bot with "Done" and the commit hash.
- If it isn't, say why in about two plain sentences.
- Write in first person, as the user. If the reason is the user's and isn't written down, ask for it.
- Give the reason itself. Don't point to the PR description or state a rule for others.
- Don't praise a bot or promise later work. A short thanks to a person is fine.
- For a person, quote the comment when replying outside its thread, and name the calls, data, and tools that were checked.
- Resolve a bot's thread after replying.
