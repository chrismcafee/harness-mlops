---
paths:
  - "harness.md"
  - "hooks/session_start.py"
  - "skills/{intent,build,eval}/**"
---

# Loop

The harness is the outer loop: Intent, Build, and Eval, from a ticket to a draft PR. `harness.md` controls it, and says which stage comes next, which skill runs it, and what waits for the user.

The inner loop is Build and Eval. Each stage's skill does the work and starts the agents it needs, and a fail the build caused goes back to Build, at most 3 times for one fail. The outer loop runs it to completion.

- `harness.md` has only the stages and the rules that apply to all of them. How to do a stage goes in its skill.
- A stage's last step invokes the next skill by its full name, such as `harness-mlops:build`, so the order isn't left to the model.
- Each stage saves what the next one needs to the branch's folder, since Build runs in an agent that can't see the conversation.
- Every session loads `harness.md` when it starts, so keep it under 6,000 characters. An open session needs a restart to get a change.
- `hooks/session_start.py` fills in `${CLAUDE_PLUGIN_ROOT}` and `${HARNESS_OUTPUTS}`, and no other placeholder.
- Keep the line that puts the user's resolver ahead of `harness.md`. The resolver rows in `docs/setup.md` depend on it.
