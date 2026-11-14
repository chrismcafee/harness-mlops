---
paths:
  - "README.md"
  - "comparison/README.md"
  - "evals/README.md"
  - "docs/**"
  - "examples/**"
---

# Docs

The docs are for an engineer deciding whether to use the plugin, or working out why it did something. Write them casual, terse, and literal: what the harness does, grounded in the code or the data, with no theory and no flowery prose.

## Every page

- Open with what the thing is. Say who does what, and to which file, tool, or PR.
- Check each claim in the code or the data, and word it as strongly as it's proven.
- Describe how things are, with no history: what something used to do, what changed since a run, what came before the current setup, or what I fixed. "These results are from before the sandbox, and the mocks have changed since" comes out. That goes in the commit message.
- Leave published scores as they are until the next run replaces them. A setting that was different in that run is a row in the table of run settings.
- Put each fact on one page. In the README, link to other pages only under Documentation. Dates and versions go in tables.
- Put "agent", "skill", "hook", or "script" after the name of one, such as "the referee agent".
- Cut slogans, metaphors, invented names, em dashes, "not X but Y", and lines that announce or repeat a point. When I point out a new one, add it to `skills/build/references/unlisted-patterns.md`.
- One line per paragraph. Headings are in sentence case and name the thing, such as "File locations and owners".

## README

The README helps a reader decide on the plugin and install it. Anything more goes in `docs/`.

- The order is what it's for, a line for each stage, the GIF, a few short claims with my goal in a box, the benchmark, known limitations, install, commands, doc links, and license.
- The GIF goes under `## Demo`, after the stage bullets, with no caption. `demo.md` has the rules for it and the other pictures.
- Lead with running several changes at once, each building unattended. Ask me before cutting the three stages.
- "The software engineer" is the person, never only "the engineer", "the agent" plans and codes, and "the harness" is what the prompts drive. "I" is only for my goal and the benchmark note.
- Give both sides of a score in words: "On result correctness, harness-mlops passed 39 of 39 checks and scored **100%**", then the same for the baseline. The baseline is "Claude Code on Opus 5.5 with no plugin".
- Link each harness in the benchmark table. Leave the tools to install as plain text.
- The badges are CI, the Claude Code version, the benchmark's evidence score, and the license. The first three are SVGs in `docs/assets/`. When the score changes, change `evals.svg` and its alt text.

## docs/

- These pages are in my first person and give the reason for each choice. Whoever runs the loop is "the software engineer".
- `docs/workflow.md` has only the flow. Sample output goes in `examples/README.md`.
- `docs/architecture.md` opens with its diagram, and `docs/troubleshooting.md` with the problems an engineer would have.

## examples/

- It's one run on one change, so the names, counts, and commit agree across files.
- `examples/make.sh` writes `evidence.nt`, the results comment, and the fails comment. Never edit those files directly.
- Change the wording of `intent.md`, `eval.md`, `pr-description.md`, or `fails.md` only when I ask.
