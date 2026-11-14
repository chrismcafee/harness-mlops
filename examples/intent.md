# Load feeds with no source schema

`load_feed()` in `loader.py` returns early when `source_schema` is missing. 2 of 39 feeds are skipped this way, with no error or log line, and their 18,204 rows never reach `clean.rows`.

## Done

1. A feed with no source schema loads every row, using the default schema.
2. Row counts match main exactly for the 37 feeds that have a source schema.
3. `clean.rows` has the same column names, types, and order as main.
4. `build_features`, which reads `clean.rows`, gives identical output to main for those 37 feeds.
5. A feed whose file is missing still raises `FileNotFoundError` with the feed's name.
6. `load_feeds` takes no more than 2 minutes longer than main.
7. `train_model`, trained on those 37 feeds, gives the same predictions as main.
8. The unit and slow tests pass.

## Private

1. The PR is open as a draft. I add the reviewers.
2. Dev job runs write to my personal dev catalog, `dev_chris`, not shared dev.
3. I need this wrapped up by end of day tomorrow.

## Decisions

- Fall back to `DEFAULT_SCHEMA`. Don't infer a schema from the file.
- Log one warning for each feed that uses the fallback.
- Line 6 is judged on `load_minutes`. Lower is better, and the baseline is main's run on the same snapshot.
- Line 7 compares predictions exactly and also reports `eval_loss`, which has to be within 0.005 of main's.

## Constraints

- No new dependencies.

## Out of scope

- Backfilling the two skipped feeds in prod.
- `export_rows`, which also reads `clean.rows`. It selects by feed, so the new rows don't change its existing output.

## How this repo does it

- Follow `load_site()` in `loader.py:88`, which already falls back to a default.
- Reuse `read_rows()` from `helpers.py`. Don't parse the file again.
- Tests go in `tests/test_loader.py`, with fixtures in `tests/data/`.
