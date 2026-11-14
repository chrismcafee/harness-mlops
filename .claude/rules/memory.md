---
paths:
  - "skills/**"
  - "agents/**"
  - "hooks/**"
  - "config/**"
  - "harness.md"
  - ".claude-plugin/plugin.json"
---

# Memory

Memory is what the harness saves on the user's computer, so a later stage or session can pick it up. `docs/architecture.md` lists each file, who writes it, and who reads it.

| Folder | Contents |
|---|---|
| `~/.local/state/harness-mlops/outputs/` | the loop's files for each branch, the evidence, and the trace |
| `~/.local/state/harness-mlops/evals/<date>/` | the results of each run of `evals/claude-plugin-eval.sh` |
| `~/.config/harness-mlops/` | the user's setup, and what the harness learned from earlier work |

- Save everything in those two folders. An update replaces the plugin's folder, Claude Code protects `~/.claude`, a restart empties `/tmp`, and a work repo is for the user's own code.
- Get a path from `outputs_root()` or `config_folder()` in `hooks/trace.py`, or from `harness-evidence folder`, since git config can move a repo's outputs.
- `evidence.nt` and `trace.nt` are append-only.
- A step reads one of the user's files if it exists, and creates it when there's first something to save. A new file needs a step that writes it and one that reads it.
- A new folder needs approval in `large_read.py` and `lock_checks.py`, and a test.
