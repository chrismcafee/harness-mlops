> | Job | What the run showed | Result |
> |---|---|---|
> | train_model | Predictions differ from two runs of main in 2.4% and 2.6% of rows. The two runs of main differ from each other in 2.5%. The training data is identical in all three. | ❌ fail |
> | slow tests | Unit tests pass. 41 slow tests pass and 3 fail with ColumnNotFoundError for visit_id. Main fails the same 3 the same way. | ❌ fail |

I looked into where each of these comes from.

**Already fails on main:** the slow tests. The same 3 fail there with the same missing column. The feature spec has listed `visit_id` since #31, and the tests read a fixture saved before that. This PR doesn't change the spec, the fixture, or these tests. I haven't checked the fixture for other missing columns.

**Changes from run to run, with or without this PR:** `train_model`. It trains on a GPU, and the model comes out a little different each time. The training data is the same in all three runs, and eval loss is 0.312 against 0.313 on main. The two runs of main used the same image, config, and GPU type, and their predictions differ from each other in 2.5% of rows. This PR's differ from theirs in 2.4% and 2.6%. I haven't traced which GPU operation varies.

**Caused by this PR:** none of these.
