# PR descriptions

Reviewers read a lot of PRs, many of them built overnight, and a wall of text or a diagram makes each one harder to take in. Write the description as two or three normal sentences that say what the change is meant to do.

- When the work has a ticket, make the first line its raw URL, such as `https://example.com/issues/DATA-142/load-feeds-with-no-source-schema`, followed by a blank line. Don't wrap it in a markdown link, since the reader should see the URL. Leave the line out when there's no ticket.
- Say what the change is meant to do, what happened before, and what happens now, in two or three sentences, the way the user would tell a teammate. Take it from the intent in `intent.md`. A bug fix explains the bug.
- Leave out diagrams, images, and a walkthrough of the files, unless the user asks for one. The diff shows the files.
- A dependency change also has a table of each package, its old and new versions, and why. It's the only table.
- Name the job, flag, or version the change is about, and leave the rest to the diff. Link related PRs. Use "I" for what the user found, since it goes out under their name.
- A number the change is compared with names where it came from, such as the tracked run or the released table.
- List small extras under "Other", one line each. Leave the section out if there are none.
- End with a Testing section: a few sentences on the tests, checks, and dev jobs from `eval.md`, what each shows, and where it runs. Write the sentences in place of `{{summary}}` and leave out the results line. `harness-evidence testing` adds the link once there's a results comment.
- Leave out status, such as "not run yet" or "passed". Results go in the results comment.
- Update the description when the code, scope, or checks change.
- Skip the repo's PR template, even if its `CLAUDE.md` asks for it.
- Open the draft without showing the description first. The user edits it and adds reviewers.
