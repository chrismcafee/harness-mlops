---
paths:
  - "skills/**"
  - "agents/**"
  - "hooks/**"
  - "config/**"
  - "templates/**"
  - "harness.md"
  - "bin/**"
  - "evals/**"
  - ".claude-plugin/**"
  - ".claude/rules/**"
---

# Drift

Drift is when the docs, diagrams, or examples say something different from what the code does. To prevent it, a change and everything that describes it go in the same commit.

| Change | Also update |
|---|---|
| A skill | the README's line for its stage, `docs/workflow.md`, `examples/README.md`, the table in `harness.md`, and the diagrams, Skills table, and Shared files table in `docs/architecture.md` |
| An agent | `docs/workflow.md`, the diagrams and Agents table in `docs/architecture.md`, and `hooks/agent_tools.py` with its docstring |
| A model | the diagram in `docs/workflow.md`, and the Skills and Agents tables in `docs/architecture.md` with the reasons under them |
| A hook | its docstring, `hooks/hooks.json`, Guardrails in `docs/architecture.md`, and the rule in `harness.md` it backs |
| `skills/eval/scripts/evidence.py` | `skills/eval/references/evidence.md`, the subcommands in `hooks/agent_tools.py`, the Agents and Saved files tables in `docs/architecture.md`, `docs/troubleshooting.md`, and `examples/`: run `examples/make.sh` and read the diff |
| A template | `templates/README.md`, whatever fills it in, and the matching file in `examples/`. A new field in `evidence.nt` or `trace.nt` goes in `templates/observability/` |
| A config example or one of the user's files | `skills/setup/SKILL.md`, the Memory table in `docs/architecture.md`, `docs/setup.md`, and the line in `harness.md` that lists the files |
| The loop's stages, the results comment's format, or the example change | `docs/assets/loop.html`, then redraw the GIF, and update its alt text in the README and This demo in `demo.md` |
| What `learnings.md` has, or who reads or writes it | `learnings.md` here, Continuous improvement in `docs/architecture.md`, and the diagram in `docs/workflow.md` |
| The file layout | `layout.md` and the `paths:` of each rule file |
| `unlisted-patterns.md`, or a file in `.claude/rules/` | my other plugins, `slack-listener` and `solutions-brief`, since most of both applies there too. Send the new text to their chats with `orca agent send`. A row that arrives from them goes in word for word, and a rule is fit to this plugin's files. I should probably break these out, with the writing files as a skills pack and the rules as a Claude plugin. |

- After a rename, find the old name, path, flag, or command with `git grep` and fix every hit.
- Render a changed Mermaid diagram, and update the line that explains its colors.
- When drift with one right answer turns up, add a test for it in `tests/test_docs.py` before fixing the doc.
