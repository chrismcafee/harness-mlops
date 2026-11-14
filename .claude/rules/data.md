# Data

The repo is public, and every tracked file ships with the plugin. Real data never goes into a file, a fixture, or a commit message.

## Never commit

- A secret, customer data, or anything copied from my work: code, data, a ticket, or a document.
- A real name, or a hint at one, of a person, company, project, repo, product, profile, job, table, catalog, bucket, channel, or host. Use a plain name for what the thing does, such as `progression`, and a role for a person, such as "the data engineer".
- A real id, such as a ticket, run, workspace, account, user, or PR in another repo.

Public tools, the sources the docs credit, and this repo's own GitHub path are fine. So is my name in `plugin.json`, `marketplace.json`, `LICENSE`, the examples, and the demo's screens. The placeholders to use are in `config.md`.

## Never collect or send

- The harness doesn't collect data from its users. Evidence and traces stay on their computer, and results go only on their own PR.
- When working on this repo, use the mocks in `evals/mocks/` and a scratch repo in a temp folder. Don't call an MCP server, change a real PR, or run a command against Databricks, AWS, Slack, or an issue tracker.
- Don't read or change a work repo. Change a sibling plugin repo only through its own session, and my files outside this repo only when I ask.

## Before a commit

- Read the staged diff: `git diff --cached | grep -nE '@[a-z0-9.-]+\.[a-z]{2,}|https?://|s3://|/Users/|[A-Z]{2,6}-[0-9]+'`. Each hit is a placeholder or a public link, or it comes out.
- Turn a miss from my own use into a case only after replacing every name, id, number, and path.
- Leave off labels such as "made up", "fake", or "sample output" when it's already clear that something is an example.
- If a real value was pushed, tell me, and wait for my OK before rewriting history.
