---
paths:
  - "skills/**"
---

# Skills

A skill is instructions Claude loads when a task needs them. Write and change one with Anthropic's [skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator), and follow its [best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices).

## Progressive disclosure

Each level loads only when it's needed, so put detail as far down as it can go.

| Level | Loads | Contents |
|---|---|---|
| `description` | in every session | what the skill does, and "Use when" with the words a person types, in the third person and under 1,024 characters |
| `SKILL.md` | when the skill starts | the numbered steps, well under 500 lines |
| `references/` | when a step names the file | the detail for that step, one topic per file |
| `scripts/` | never, only the output does | work that has to come out the same every time |

## Writing one

- Start from a case the plugin fails, and add the least text that passes it. Leave out what Claude already knows.
- Be as exact as the step is fragile: a goal where several ways work, a template where the format matters, and an exact command where one mistake breaks it.
- End a step that can fail with a check, and say what to do when it fails.
- When a skill doesn't start on a plain ask, fix its `description`.

## In this plugin

- Name a template in `SKILL.md` as `${CLAUDE_PLUGIN_ROOT}/templates/<folder>/<file>`, since the path is only filled in there and in an agent's file. A reference says "the template that `SKILL.md` names".
- `build` starts the builder agent, which doesn't see the conversation, so put all it needs in its prompt or on disk. The agent's instructions are in `agents/builder.md`. It runs without pausing, and asks the user only for access Claude can't get, such as a sign-in.
- Before a step that writes prose, have Claude read `writing-style.md`, `tropes.md` in two reads, and the Prose sections of `unlisted-patterns.md`.
- Write "Claude" and "the user" in skills, agents, and `harness.md`, with no unclear "you".
