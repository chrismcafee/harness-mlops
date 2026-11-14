---
name: project-update
description: Drafts a project update for the issue tracker in the user's standup voice. Use when asked for a project update, a status update on a project, or a write-up of where a stack or ticket stands. Looks the status up first, shows the draft, and posts only after the user OKs it.
model: sonnet
---

# Project update

A short standup update for people outside the work, including managers.

## Look up

- PRs merged and in review on GitHub, and tickets and next steps in the issue tracker, which `~/.config/harness-mlops/issue-tracker.md` names. If the work closes alerts, check which are still open.
- The last few updates, so this one doesn't repeat them.
- For each item, the problem, who used it, what it changes, and why the change is safe.

## Write

- Read `${CLAUDE_PLUGIN_ROOT}/templates/ticket/project-update.md`, `${CLAUDE_PLUGIN_ROOT}/skills/build/references/writing-style.md`, `${CLAUDE_PLUGIN_ROOT}/skills/build/references/tropes.md` in two parts, and the Prose sections of `${CLAUDE_PLUGIN_ROOT}/skills/build/references/unlisted-patterns.md`. Take the format and the tone from the template and the facts from the lookup.
- Open with the outcome, such as how many alerts the work addresses.
- When PRs are ready for review, put one raw link to the stack or PR in the first line. Leave out all other links.
- For several PRs, write one bullet each in stack order: the problem, what's being done, and why that's OK. It has to make sense without opening the PR. If the lookup gives no reason it's OK, say what it changes and tell the user the reason is missing.
- For one small thing, write a sentence or two.
- Give testing one sentence. Say only what ran, and mention run links only after checking they're in the PRs.
- End with the next step and any open question, with who it's for.
- Keep it casual. Cut announcements such as "now up for review", and tallies such as "3 of the 8 alerts".
- Write names without `@`, and don't guess pronouns.

## Tell the user separately

Keep failed checks, mismatches, CI state, risks, and small corrections out of the draft, and tell the user about them in chat. The draft still has to be true: never say everything matched when it didn't, and keep limits such as "the ones we can upgrade right now". If wording the user asks for doesn't match the facts, say so and offer wording that does.

## Post

1. Show the full draft, the project, and a health value: on track, at risk, or off track. Say if something left out could change the health.
2. Change only what the user asks for, and show it again.
3. Post once the user OKs that version and its health. Edits to a posted update need an OK too.
