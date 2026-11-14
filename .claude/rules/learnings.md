# Learnings

Learnings are the harness's continuous improvement loop. What a run or my feedback teaches is saved in `~/.config/harness-mlops/learnings.md`, outside the repo, read back in on the next piece of work, and in time built into my config or the harness.

1. **Read.** In a work repo, the scout agent reads the repo's section at Intent, and what applies goes in `intent.md`. In this repo, read the `harness-mlops` section before the first change.
2. **Work.** In a work repo, run the loop. In this repo, make the change directly, without the loop, and fix the same problem everywhere it comes up. When a session in another repo sends the feedback, read its branch's files and `trace.nt` first.
3. **Write.** The retro adds a line at the end of Eval for a mistake that would happen again, under the repo's heading, or under `harness-mlops` when the harness caused it. In this repo, add one after feedback that would apply again. A line has what to do, then the PR or the date it came from, and never a secret.
4. **Improve.** When we work on improvements, go through the lines with me. Move each one to where it belongs, and delete it from the file:

| Learning | Goes in |
|---|---|
| Specific to some work, such as a repo's command, a profile, or a known-good run | the user's config, which isn't tracked: `commands.md`, `infra.md`, `baselines.md`, or another file in `~/.config/harness-mlops/` |
| General, such as a better instruction for a skill or an agent in the inner loop | the harness: that skill, agent, hook, or rule, with an eval case or a test when one can catch it. Wording goes in `skills/build/references/unlisted-patterns.md`. Take the real names out |
| No longer true, or already covered | nowhere |

A specific line with no config file that fits stays, up to about 20 lines a repo.

The loop's own steps are in `skills/eval/references/retro.md` and `skills/intent/references/scouting.md`. Change them together, since what one writes the other reads.
