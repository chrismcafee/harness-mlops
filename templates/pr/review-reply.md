# Review replies

## Fixed, to a bot

> Done, <commit hash>.

## Not changed

> <Whether it's intentional or where it comes from.> <Why it stays.>

For example, when a bot asks for a removed line to go back in the repo's `CLAUDE.md`:

> This one's intentional. I'm noticing most people trust their Claude to write a good enough summary, and you can always edit it after. I'd rather the repo guide not conflict with different people's habits.

A bot flags a raised version floor:

> This floor did come from the dependency bump in #120. I'm leaving it, since the lock already resolves packaging to 26.4, so lowering it wouldn't change what we install.

## A question from a person

> <The answer.> <The calls, data, and tools that were checked.> <What differed.>

For example, when a person asks whether a library bump breaks any calls:

> Thanks for the callout. I ran the `filekit` calls we use (`ls`, `open`, `get`, `put`, `rm`) on 1.4 and 2.0. Reads were on `example-bucket` and writes were on a local mock S3 (moto). The results matched. The only difference I found is that `ls` now shows a file you just wrote, where the old version could leave it out.
