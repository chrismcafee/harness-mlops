# One change through the loop

The software engineer's prompt was "the loader seems to drop rows when a feed has no source schema. pls look into the cause and lets fix it". The fix has 8 lines of done, and this page follows line 3.

## Files from this change

| File | Contents |
|---|---|
| [`intent.md`](intent.md) | What has to be true when the work is done |
| [`eval.md`](eval.md) | The checks generated from it |
| [`pr-description.md`](pr-description.md) | The description on #42 |
| [`results-comment.md`](results-comment.md) | Every check with what checked it, its run, and its result, and a sign-off box for each |
| [`fails.md`](fails.md) | The cause of each fail, as the triage agent wrote it |
| [`fails-comment.md`](fails-comment.md) | The reply on the PR, with the text from `fails.md` |
| [`evidence.nt`](evidence.nt) | The runs in the results comment and each fail's cause, as RDF triples |
| [`make.sh`](make.sh) | Regenerates `evidence.nt` and both comments |

## The intent and its check

The software engineer chose the default schema in the interview. Intent wrote the line, and the check that proves it:

```text
intent.md
  3. `clean.rows` has the same column names, types, and order as main.

eval.md
  3. `compare_schema` prints `0 of 64 columns differ`, checking name, type, and position.
```

The software engineer approved both files.

## The first build

```text
* Skill(harness-mlops:build)
* Write(~/.local/state/harness-mlops/outputs/pipelines-3f9c2a1e/load-rows/build.md)
* Bash(pytest tests/test_loader.py)           1 failed, as expected
* Edit(loader.py)
* Bash(pytest tests/test_loader.py)           14 passed
* mcp__github__create_pull_request            draft #42
```

`build.md` now exists, so `intent.md` and `eval.md` are locked. The unit tests pass, and the inner loop is done. The new feeds load, but none of the tests compares a column's type with main.

## The fail

Eval runs the job in dev and records the run in `evidence.nt`, which also locks the existing tests:

```text
<urn:ev:run:6bd46466c1be> <urn:ev:proves> "`clean.rows` has the same column names, types, and order as main." .
<urn:ev:run:6bd46466c1be> <urn:ev:why> "1 of 64 columns differs" .
<urn:ev:run:6bd46466c1be> <urn:ev:result> "fail" .
<urn:ev:run:6bd46466c1be> <http://www.w3.org/ns/prov#used> <urn:ev:commit:65c64384f68484ed680b2916cd1bbf8f04419063> .
<urn:ev:run:6bd46466c1be> <urn:ev:output> "out/6bd46466c1be-compare_schema.txt" .
```

The triage agent compares the two tables, finds the cause, and adds a record that points back at the run:

```text
<urn:ev:cause:ee1cc1b0c1a5> <urn:ev:explains> <urn:ev:run:6bd46466c1be> .
<urn:ev:cause:ee1cc1b0c1a5> <urn:ev:cause> "stack" .
<urn:ev:cause:ee1cc1b0c1a5> <urn:ev:why> "DEFAULT_SCHEMA has loaded_at as a string" .
```

A cause of `stack` means this branch caused the fail, so the fail goes back to Build:

```text
$ harness-evidence trips
build   `clean.rows` has the same column names, types, and order as main. [compare_schema]: trip 1 of 3 back to Build
```

## The second build

Eval gives the builder agent the check, its output, and the cause. The check is locked, so the fix goes in the code, where `loaded_at` becomes a timestamp in `DEFAULT_SCHEMA`. Eval runs the job again at the new commit and appends a second record.

```text
<urn:ev:run:a3acbb4c68d1> <urn:ev:proves> "`clean.rows` has the same column names, types, and order as main." .
<urn:ev:run:a3acbb4c68d1> <urn:ev:why> "0 of 64 columns differ" .
<urn:ev:run:a3acbb4c68d1> <urn:ev:result> "pass" .
<urn:ev:run:a3acbb4c68d1> <http://www.w3.org/ns/prov#used> <urn:ev:commit:7db780b72cd9e58bf0f290be70191e473150918e> .
<urn:ev:run:a3acbb4c68d1> <urn:ev:url> <https://example.com/runs/457> .
```

The reporter agent edits the results comment once the fix is in. The version with the fail is still on the PR, in the comment's edit history:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../docs/assets/history-dark.png">
  <img src="../docs/assets/history-light.png" width="620" alt="The results comment on #42 with its edited menu open. It lists the latest edit, an edit 1 hour ago, and when the comment was created 2 hours ago.">
</picture>

## The judgment

The referee agent opens the second run, sees 0 of 64 columns differ at the latest commit, and calls line 3 proven. Lines 7 and 8 still fail for reasons that aren't this PR's, so they go to the software engineer:

```text
* Agent(harness-mlops:reporter)               6 pass, 2 fail, posted on #42
* Agent(harness-mlops:triage)                 neither fail caused by this PR
* Agent(harness-mlops:referee)                6 of 8 proven, causes hold up

  2 fails are yours to decide:
  - slow tests: the same 3 fail on main
  - train_model: predictions differ in 2.4% of rows. Two runs of main differ in 2.5%.
  Accept them, and post the comment on where they come from?

> yes to both

* mcp__github__add_issue_comment              posted on #42
* Agent(harness-mlops:reviewer)               diff matches the intent

  #42 is still a draft. Mark it ready when you've read the report.
```

After the software engineer's OK, the harness posts the triage agent's reply under the results:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../docs/assets/fails-dark.png">
  <img src="../docs/assets/fails-light.png" width="620" alt="A comment on #42 that sorts the fails by cause. The slow tests already fail on main. The train_model predictions change from run to run, with or without this PR. None of the fails are caused by this PR.">
</picture>
