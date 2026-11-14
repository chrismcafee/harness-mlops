# Writing style

For PR descriptions, PR comments, commit messages, READMEs and docs, code comments, and reports.

The reader is a reviewer or an engineer with the code open. Give them what the diff can't show, and stop.

## All writing

A more specific section below wins where it differs.

- This file has the high-level instructions. The wording to leave out, with examples, is in two lists in the same folder: `tropes.md`, the public one, and `unlisted-patterns.md`, the user's own. Read both right before writing, and avoid the patterns in them. `tropes.md` is over 600 lines, so read it in two parts. In `unlisted-patterns.md`, read the sections that fit what's being written.
- A new pattern goes in `unlisted-patterns.md`, not here.
- Casual, terse, and literal. To a person, such as in a PR comment, also kind: say the hard thing plainly, the way a kind person would.
- Don't copy the tone of the user's chat messages, which are terse.
- Say the literal thing: who does what, and to which file, tool, or PR.
- Open with what the thing is, before who uses it or why it was made.
- Make each sentence easy to read on the first pass.
- Use the everyday word, such as "use" for "usage". If nobody talks like that, change it.
- The caveat to the everyday word, and to both lists, is a software term. A software term is one that software, data, and ML engineers use for one specific thing, property, or operation, and would look up by that word: "deterministic", "idempotent", "parallelization", "streaming", "backfill", "lineage", "least privilege", "race condition". The test is whether the plainer wording says less. "Gives the same result when run twice" says less than "idempotent", so "idempotent" stays.
- Write in those terms. When the field has a word for the thing, use it in place of a description of it: "parallelizes the checks" for "runs the checks at the same time".
- A word that only sounds like a software term gets no pass, such as "leverage" or "robust", and neither does a term used as a figure of speech, such as "load-bearing" for important. A term used for the thing it names is fine, such as "a gate on each push".
- Repeat the noun. Don't point back at an earlier sentence with a bare "this", "that", "these", or "those", and don't use "it", "they", "them", "one", or "there" where the reader has to work out what's meant. A pointer makes the reader look back and remember, which is work for the reader.
- Build a sentence so it needs few small words such as "the", "of the", "it", and "its": "data lineage" for "the lineage of the data". Then cross out every word the sentence reads fine without, such as an optional "that". The repeated noun stays. It can feel repetitive, but it's easier to read than a pronoun and says what's meant.
- In a README, a docs page, or a plugin's description, name who or what acts, and don't talk to the reader. A message to a person can say "you".
- Put "agent", "skill", "hook", or "script" after the name of one, such as "the principal engineer agent" or "the build skill". An agent named for a job reads as a person without it. Keep the bare title for a person.
- Check each claim in the code, the data, or the ticket before writing it down. Get names, numbers, and statuses from the source, and match the wording to how well the claim is proven.
- When the user dictates a change, write what they said and stop.

## PR descriptions and comments

- Write in the first person, as the user, since it goes out under their name.
- Start with what changes for whoever runs or reads the code, then what happened before.
- Name the function, file, job, or table, and give the number that was measured, with where it came from.
- Put what a run showed in the results comment, and leave status out of the description.
- A reply to a reviewer answers the point they made, in about two sentences.
- Explain a change in a few plain sentences. No diagram unless the user asks.
- Don't price work in engineer-days.

## READMEs and docs

- Write for someone who has never seen the repo. Say what the thing does, then how to run it, with a command they can paste.
- Describe it as it is now. Git has the history.
- Put each fact in one place and link to it.
- Match the headings, names, and length of the docs already in the repo.

## Code comments and docstrings

- Most lines need no comment. Write one for what the code can't show, such as a limit in another system, a unit, or why the obvious way fails.
- A comment often excuses bad code. Before writing one that explains how the code works or why it's odd, go back to the code and try a clearer name, a smaller function, or a simpler branch. Write the comment only if the code still needs it after that.
- Keep it to a line where possible, and shorter than the code under it.
- A comment block over a function, a job, or a config says what it does and what it needs. It doesn't walk through the lines below it.
- A docstring says what the caller gets and what raises. Leave out what the signature already shows.
- Describe the code as it is. Leave out what it used to do, what changed, which version something was true as of, and "no longer", "now", "previously", and "since #1920".
- Leave out names, dates, ticket numbers, and who confirmed what. Git and the PR have those.
- No TODOs, banners, or notes to the reviewer.

## Project updates

- Standup voice. The examples are in `templates/ticket/project-update.md`.
