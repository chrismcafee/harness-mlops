---
paths:
  - "agents/**"
  - "skills/*/SKILL.md"
  - "comparison/run.py"
---

# Models

Each skill and agent sets its own `model:`, and I keep testing the choice. When a model comes out or a step changes, ask:

- Does a cheaper model get the same result?
- Would a larger model let me delete instructions, code, or an agent?

Run the same cases on each model and compare the scores, the cost, and the time. Keep the cheapest setup that scores the same. Suggest a comparison to me with its cost before running it.

| Model | Current use |
|---|---|
| `haiku` | wide reading with no judgment calls |
| `sonnet` | writing up recorded facts, and short text |
| `opus` | writing code, and tracing a fail to its cause |
| `fable` | where a mistake costs the most: the `intent` skill, the referee agent, and the reviewer agent |

Use the alias, so it follows the latest model. A pinned id has a YAML comment above it with the reason and when the pin can go. `agents/builder.md` has one.
