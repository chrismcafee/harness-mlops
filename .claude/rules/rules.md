---
paths:
  - ".claude/rules/**"
---

# Rule files

These files guide Claude when it changes this repo. The plugin's users never load them.

- One topic per file, named for the topic. Open with what the topic is and why it matters here.
- Keep a rule to a sentence or two that Claude can act on, with a command, path, or example. Give a reason only when someone would undo the rule without it.
- Add `paths:` when a rule matters only for some files. A file without it loads in every session, so keep those few and short.
- Leave out what the code, a doc, or another rule already says.
- In these files I'm "I" and "me". "The user" is whoever runs the plugin.
