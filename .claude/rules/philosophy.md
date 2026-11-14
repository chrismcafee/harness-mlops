# Philosophy

harness-mlops is a coding harness that gives an engineer results they can trust, with evidence behind every decision that led to them. It's built for coding first and MLOps second.

- The engineer's time goes into Intent and Eval. Build runs unattended.
- `eval.md` comes from `intent.md`, and the agent keeps changing the build until the eval passes.
- The agent can't change a check or a test to get a pass.
- Each stage says what's automatic and what waits for the user.
- Keep it small. When the model can do without a step, an agent, or a hook, take it out.

If a change I ask for breaks one of these, tell me which one before making it.
