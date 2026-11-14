# Heads-up comment

One PR comment that tells each person whose code or open PR the change affects what changed for them. Draft it after the review and before the eval report. The user approves it before it's posted.

## People to tell

Start from the paths the coverage step traced: the callers, downstream jobs, and table readers that the diff doesn't change but whose behavior it does. People who only touched the changed files are left to GitHub's suggested reviewers and CODEOWNERS.

1. For each affected path, find who worked on it in the last six months, with the GitHub MCP tool `list_commits` and its `path` and `since`. `git log -L :<function>:<file>` narrows it to one function. A reader in another repo is found only when that repo is cloned locally, so name the ones that weren't checked.
2. List the other open PRs, drafts included, with `list_pull_requests`, and keep the ones this change affects: a PR that edits a file this one edits, or that edits or calls a function, table, job, or config key this one changes. `pull_request_read` has each one's files with the method `get_files`. Read the diff of each candidate with `get_diff` before keeping it.
3. Leave out the user, bots, whose login ends in `[bot]`, anyone who can't be mentioned in the repo, and the other PRs in the same stack. `list_repository_collaborators` has who can be.
4. Add each team or dashboard that reads a table whose values change, when the ticket, its comments, the repo's docs, or the user named it. A team with no login is named in plain words, such as "the site team", with the table and what changes in it, or that it's unchanged and how that was checked.
5. Keep at most three people for code paths, picked by how much the change alters their path and how recently they worked on it. Keep every affected open PR. List anyone dropped in the eval report.

The user's own open PRs that are affected go in the eval report and not in the comment.

## The comment

- Use the template that `SKILL.md` names. The example below has it filled in.
- One comment, with a short opening line and one line for each person.
- Each line has the `@login`, the behavior that changed, where their code or PR meets it as a file and line or a PR number, and what the check for that path showed. For an open PR, say what will conflict or behave differently once either one merges.
- Write it in first person as the user, informally. Say "I noticed you worked on" only when the commit or PR backs it.
- Give facts and no requests. The user adds a question or asks for a review themselves.
- Before writing it, read `${CLAUDE_PLUGIN_ROOT}/skills/build/references/writing-style.md`, then `${CLAUDE_PLUGIN_ROOT}/skills/build/references/tropes.md` in two parts, then the Prose sections of `${CLAUDE_PLUGIN_ROOT}/skills/build/references/unlisted-patterns.md`.

```markdown
Heads-up for a few people this touches:

- @avery `load_site()` now raises on a feed with no source schema, where it used to skip the feed. `nightly_refresh.py:41` calls it without a try, and I noticed you added that call in October. The nightly job ran with no errors in dev on all 37 feeds.
- @sam #212 also edits `schema_defaults.yaml`. This PR renames `default_schema` to `fallback_schema` there, so whichever merges second will need the new key.
```

## Approval

- Show the draft in the eval report under "Heads-up", with the commit or PR behind each line.
- The user can change it, drop a person, or skip it. Post it with `add_issue_comment` only after their OK, since it notifies people.
- Don't add anyone as a reviewer. Say who the user might add, and leave it to them.
- When nobody is found, say so in the eval report and post nothing. A named reader of a released table counts as found, with or without a login.
- If a later commit changes the affected paths after the comment is posted, draft a follow-up and get the user's OK again.
