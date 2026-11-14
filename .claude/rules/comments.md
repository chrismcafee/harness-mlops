---
paths:
  - "**/*.py"
  - "**/*.sh"
  - "bin/**"
  - "**/mocks/**"
---

# Code comments

Clear names and simple code do most of the explaining. Add a comment where the code would surprise a reader, or where they need something it can't show, such as an outside limit.

- A comment often excuses bad code. Before writing one that explains how the code works or why it's odd, go back to the code and try a clearer name, a smaller function, or a simpler branch. Write the comment only if the code still needs it after that.
- A script opens with a docstring or comment block on what it does and how to run it. Other comments are a line or two.
- Explain a number by what sets it, such as `# the gateway closes idle connections at 30 s`.
- Describe the code as it is. History, decisions, ticket ids, and notes to a reviewer go in the commit message.
- Skip comments that repeat the code, such as `# Loop over the tickets`, and docstrings that repeat the signature.
- No banners, such as `# ===== Helpers =====`, and no emoji in output or logs, apart from the ✅ and ❌ in the PR's results comment.
