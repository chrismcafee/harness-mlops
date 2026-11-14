# Layout

The plugin is the repo root, so a session on a clone install uses an edit as soon as it's saved.

| Path | Contents |
|---|---|
| `harness.md` | the loop, loaded into every session |
| `skills/<name>/SKILL.md` | one stage or command, with detail in `references/` and code in `scripts/` |
| `agents/<name>.md` | one agent with one job |
| `hooks/` | the guardrails and the trace |
| `.githooks/` | the git hooks for work on this repo, which aren't the plugin's hooks |
| `templates/` | the format of each file, comment, and report the harness writes |
| `config/` | an example of each of the user's files |
| `evals/` | cases that grade model output, the mocks they use, and the check of their sandbox |
| `tests/` | checks on the code and the docs |
| `comparison/` | the benchmark against other harnesses |
| `examples/` | one run's output |

- Read the skill, hook, or agent before writing about it or changing it.
- Point to a template by its full path. Don't copy its format into a skill, an agent, or a script.
- Name a file for what it is. A file that plays a person has `persona` in its name, such as `engineer-persona.md`, the way an agent's file is in `agents/`.
- Ask me before adding a new kind of file.
