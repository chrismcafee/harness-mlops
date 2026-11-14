---
paths:
  - "**/*.py"
  - "**/*.sh"
  - "bin/**"
---

# Scripts

Most of this repo is instructions for an LLM. Use a script for work that should come out the same every time, such as recording evidence, reading a trace, checking files, or filling in a template. A script runs offline, can be tested, and only its output uses tokens. Leave judgment to the LLM.

- Python scripts are executable and import only the standard library, since a plugin has no install step.
- Shell scripts have `set -euo pipefail` after the opening comment.
- An error says what went wrong and what to do next, so Claude can fix it without reading the source.
- A script Claude calls by name has a wrapper in `bin/`, as `bin/harness-evidence` does.
- A `noqa` has its reason on the same line.
- `hooks/trace.py` shadows the standard `trace` module on purpose. A script outside `hooks/` that imports it adds `hooks/` to the path first and says so in a comment.
