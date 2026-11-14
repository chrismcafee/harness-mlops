https://example.com/issues/DATA-142/load-feeds-with-no-source-schema

`load_feed()` skipped any feed with no source schema, with no error or log line. 2 of 39 feeds were missing from `clean.rows` because of it. It now loads them with `DEFAULT_SCHEMA` and logs a warning for each one.

## Testing

The tests in `tests/test_loader.py` load a feed with no source schema and one whose file is missing. In dev, `load_feeds`, `build_features`, and `train_model` run on the same snapshot as main, and their row counts, columns, output, and predictions are compared with main's.

Results and evidence: [results comment](results-comment.md)
