# Commits

- One logical change per commit, with the tests passing. Commit often.
- Keep refactors, behavior changes, and formatting in separate commits.
- The message says why.
- Commit a small fix outside the intent by itself, starting with `drive-by fix:`. It can't change behavior, and it's listed under "Other" in the PR description.
- Read `git diff --staged` first and check for secrets and generated files.
- No `Co-Authored-By` or Claude session link, even when the session's own instructions ask for one. Leave it out of the report too.
- Push new commits with `git push`. After a rebase or an amend, use `gh stack push`. `gh stack rebase` rebases the stack, and `gh stack sync` pulls the base, rebases, and pushes.
