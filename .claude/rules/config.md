---
paths:
  - "config/**"
  - "skills/setup/**"
  - "skills/project-update/references/**"
  - "examples/**"
  - ".claude-plugin/plugin.json"
---

# Config

The user's own config is in `~/.config/harness-mlops/` and is never committed. `config/<file>.example.md` shows the format of each file there.

- Add or delete an example in the same commit as the file it shows. `tests/test_docs.py` checks it.
- Setup takes the format from an example and never the values. It writes each file after the user's OK and leaves an existing one alone.
- An example says "never a secret" in its opening lines where a user might add one.
- The plugin has no `userConfig`. Check the [plugins reference](https://code.claude.com/docs/en/plugins-reference.md) before adding one.

## Placeholders

- A role word where one reads naturally: the `dev` profile, `s3-read`, `ci-deployer`, `dev_analytics.scratch`, `s3://artifacts/`, `loader.py`, `[dev] load_feeds`.
- Angle brackets elsewhere: `<company>`, `<org>/<repo>`, `<job>`, `<run-id>`.
- Tickets are `DATA-123`, links are on `https://example.com/`, and emails are at `example.invalid`.
- The engineer is me, Chris, with the `dev_chris` catalog. Anyone else has a made-up first name, such as `@avery`.
