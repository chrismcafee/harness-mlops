Every dev job runs on the same input snapshot as main's baseline run.

1. `pytest tests/test_loader.py::test_no_schema_loads_every_row` passes. The fixture has 120 rows and 120 load. With the fallback removed, the test fails.
2. `load_feeds` runs in dev, then `compare_counts` prints `0 of 37 feeds differ`. The two fallback feeds load 18,204 rows between them.
3. `compare_schema` prints `0 of 64 columns differ`, checking name, type, and position.
4. `build_features` runs in dev on the new table, then `compare_rows` prints `0 rows differ` for the 37 feeds. No tolerance.
5. `pytest tests/test_loader.py::test_missing_file_names_the_feed` passes. With the error swallowed, the test fails.
6. `load_minutes` from the run in check 2 is within 2 minutes of main's.
7. `train_model` runs in dev, then `compare_rows` prints `0 rows differ` against main's predictions. `eval_loss` is within 0.005 of main's. Two runs of main are compared with each other the same way.
8. `pytest tests` and `pytest tests --slow` both exit 0.

Private:

1. The PR is a draft: `pull_request_read` with the method `get` has `draft` as `true`.
2. The parameters of the runs in checks 2, 4, and 7 name only `dev_chris` schemas for output.
3. The last run in `evidence.nt` is recorded before end of day tomorrow.

A check fails if its job fails, its output can't be read, or its result differs from what's written here.
