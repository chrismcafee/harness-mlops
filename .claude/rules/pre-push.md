# Pre-push

`.githooks/pre-push` runs on every push and refuses it if a step fails. Every push to `main` is an update for the plugin's users, so this is the last check before they get it.

| Runs | Why |
|---|---|
| Each commit has a GitHub noreply email | keeps a real address out of a public repo |
| All of CI, with act, on a fresh clone of the commit | catches a file that was never committed, which a run in my checkout can miss |

- Docker has to be running.
- If CI fails, read `~/.cache/harness-mlops/ci.log`, fix it, and push again.
- `--no-verify` skips both. Use it only when I say so for that push.
