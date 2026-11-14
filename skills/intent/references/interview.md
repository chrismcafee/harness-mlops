# Interview

Resolve every open decision before writing `intent.md`.

- Ask one question at a time and wait for the answer.
- When the session has the `AskUserQuestion` tool, ask with it, one question a call. The recommended answer is the first option, with its reason, and the other real choices come after it.
- When the session doesn't have the tool, as in an eval run, ask in a message. Keep it to a line or two, plus a recommendation that "yes" accepts, as in the example below.
- Start with the questions that other questions depend on.
- Say how many questions are left.
- Look facts up in the code, data, or tickets. Ask the user only for decisions.
- Include only the fact the decision depends on. Other findings go in `intent.md`.

```text
Q3 of about 6. Drop the old flag now, or keep it as a no-op for one release?
Recommended: drop it, since no caller in the repo passes it.
```

Stop when nothing is open or assumed and the user confirms it.
