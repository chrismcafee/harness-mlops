# Pull requests

None. I give feedback in chat, and changes are pushed to `main`. Anyone else installs the plugin from the marketplace, or forks the repo and edits their own copy.

## Pushing

Local commits can have my run details in them, so squash into the first commit before each push:

1. Run `git status`, and stop if another session has unsaved work.
2. `git reset --soft $(git rev-list --max-parents=0 HEAD)`
3. `GIT_COMMITTER_DATE="2026-11-13T22:00:00-08:00" git commit --amend --no-edit --date="2026-11-13T22:00:00-08:00"`, which is when I started the project.
4. `git push --force-with-lease`. The `shared_data.py` hook denies it until the clone sets `git config harness-mlops.askForceWithLease true`.

- Never use `--force` or `--mirror`, and never squash or force push in another repo.
- Use `git` over SSH, since `gh` may be signed in to another account.
- Tell me about any commit that's still only local.
