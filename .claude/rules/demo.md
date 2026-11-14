---
paths:
  - "docs/assets/**"
  - "README.md"
  - "examples/**"
---

# Demo

The demo is the README's GIF. Someone new to the plugin follows it at a glance, so the pace and the mouse show whether a person or an agent is doing the work.

## Pace

- Start slow. A new viewer needs time to learn the screen and the steps.
- Give a person's steps the most time, since they have to read and decide, such as reading a ticket, approving `intent.md`, or accepting a fail.
- Keep the agents' work quick. It runs in the background, and a viewer doesn't have to read every line.
- A progress bar along the bottom shows how much is left, since a reader often scrolls to the GIF partway through. It moves smoothly, through the long holds too.
- Watch the whole GIF at full speed before a commit, in light and dark, and open it for me.

## Transitions

- Show a cause before its effect. A command is typed out on an empty prompt line, then entered, and its result comes in the next frame. No command appears with its result already under it.
- Show each confirmation happen: the question, the person's answer being typed or the button being clicked, then a change on that line or button, such as the yellow highlight, then what it started.
- Type only what a person types. A command an agent runs, or a PR it opens, appears at once.
- Show an agent working by its progress: a line on what it's doing, then each item it finishes, marked done one at a time, such as `...` changing to `read`. Agents that work at the same time are side by side and move together.
- Change one thing between frames, and keep everything else where it was.
- When a person reads something, move the mouse left to right under its first line, then hold the frame. When they click, show the mouse on the button.
- Only a person has a mouse, and their color is yellow. What they're reading or clicking is highlighted only while the mouse is on it, so an agent's writing appears plain. An agent never has a mouse, even when it works in the same app.
- When an agent changes something in an app, such as posting a PR comment, outline that item in the agent's color with a tag that says what the agent did, such as "posted by harness-mlops". The badge says the agent's name too.
- A frame has one actor. When a person reads what an agent wrote, show the writing first, then the reading, each with its own badge.

## Personas and names

- The steps, badges, and captions explain the demo, so they name a persona, such as "software engineer", and never a person. A viewer should see themself in that role.
- The screens show the tool in use, so the ticket, the PR, and the comments have names, such as Christopher. When an example needs a name, use mine first.
- The badge says who is acting, so the caption starts with the action: "Approves both", not "Christopher approves both".

## Screens

- Draw each tool as a small version of itself, so a viewer knows it before reading a word. Copy its layout, colors, fonts, and the few features the step uses, such as Databricks' left sidebar, or a terminal's monospace text and prompt line.
- Take the look from the tool itself or its public design system, such as Primer for GitHub, in both its light and dark themes.
- Leave out any menu, button, or panel the step doesn't use, and keep the text large enough to read at the README's width.
- Draw it in HTML with the names `examples/` uses. Never use a screenshot of a real workspace.

## This demo

- It shows the change in `examples/`, from the ticket to a PR that's ready for review, with one trip back to Build. The persona is the software engineer, and on the screens I'm "Christopher". The tools are Linear, Claude Code in a terminal, GitHub, and Databricks with MLflow.
- The slow steps are the ticket, the interview, reading and approving `intent.md` and `eval.md`, the last fail, the spot checks, and marking the PR ready. Build and Eval are the quick ones, except the failed job and its cause, which hold long enough to read. The agent's color is purple.
- The fifth value of each entry in `F`, in `docs/assets/loop.html`, is how long the frame shows, in milliseconds.

## Pictures

- `docs/assets/make.py` draws each one from the HTML beside it, in light and dark. Edit the HTML, run `uv run docs/assets/make.py`, and commit both.
- Alt text is literal: what the picture is, then what happens in order. Say anything the reader needs in the text too.
