# Pre-commit

`.githooks/pre-commit` runs quick checks on the staged files, so a small mistake is fixed before it's in a commit. The list is in `.pre-commit-config.yaml`.

| Runs | Why |
|---|---|
| `markdownlint-cli2` | most of the repo is markdown that an LLM reads |
| `ruff` | catches errors in the hooks and scripts |
| `pytest` | the hooks still decide correctly, and the docs match the code |

Turn on both git hooks once per clone with `git config core.hooksPath .githooks`.
