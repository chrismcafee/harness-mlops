## Test results

8 checks: 6 pass, 2 fail.

8 decided by code, 0 by an LLM judge.

Every run is at `7db780b`.

| # | Check | Job | Checked by | What the run showed | Run | Result |
|---|---|---|---|---|---|---|
| 1 | A feed with no source schema loads every row, using the default schema. |  | Repo test `tests/test_loader.py::test_no_schema_loads_every_row`: loads a 120-row fixture feed that has no schema | all 120 rows of a fixture with no schema load | `pytest tests/test_loader.py::test_no_schema_loads_every_row` | ✅ pass |
| 2 | Row counts match main exactly for the 37 feeds that have a source schema. | load_feeds | Script `compare_counts.py`: counts each feed's rows in dev and on main | 0 of 37 feeds differ | [run](https://example.com/runs/456) | ✅ pass |
| 3 | `clean.rows` has the same column names, types, and order as main. | compare_schema | Dev job | 0 of 64 columns differ | [run](https://example.com/runs/457) | ✅ pass |
| 4 | `build_features`, which reads `clean.rows`, gives identical output to main for those 37 feeds. | build_features | Dev job | 0 rows differ, with no tolerance | [run](https://example.com/runs/458) | ✅ pass |
| 5 | A feed whose file is missing still raises `FileNotFoundError` with the feed's name. |  | Repo test `tests/test_loader.py::test_missing_file_names_the_feed` | raises FileNotFoundError and names the feed | `pytest tests/test_loader.py::test_missing_file_names_the_feed` | ✅ pass |
| 6 | `load_feeds` takes no more than 2 minutes longer than main. | load_feeds | Dev job | 42.3 minutes, against 41.8 on main | [run](https://example.com/runs/456) | ✅ pass |
| 7 | `train_model`, trained on those 37 feeds, gives the same predictions as main. | train_model | Dev job | Predictions differ from two runs of main in 2.4% and 2.6% of rows. The two runs of main differ from each other in 2.5%. The training data is identical in all three. | [run](https://example.com/runs/459), [mlflow](https://example.com/mlflow/runs/7f3a) | ❌ fail |
| 8 | The unit and slow tests pass. | slow tests | Repo test `tests, with --slow` | Unit tests pass. 41 slow tests pass and 3 fail with ColumnNotFoundError for visit_id. Main fails the same 3 the same way. | `pytest tests --slow` | ❌ fail |

### Metrics

| Run | Metric | Baseline | Value | Change | Reads | Bound |
|---|---|---|---|---|---|---|
| load_feeds | load_minutes | 41.8 | 42.3 | +0.5 | worse | inside: at most 43.8 |
| train_model | eval_loss | 0.313 | 0.312 | -0.001 | better | inside: within 0.005 of baseline |

### Sign-off

For the author to tick on GitHub after opening the run or output behind the row with that number. A new run of a check clears its box.

0 of 8 signed off.

- [ ] 1. pass at `7db780b`: A feed with no source schema loads every ...
- [ ] 2. pass at `7db780b`: Row counts match main exactly for the 37 ... (load_feeds)
- [ ] 3. pass at `7db780b`: `clean.rows` has the same column names, types, and ... (compare_schema)
- [ ] 4. pass at `7db780b`: `build_features`, which reads `clean.rows`, gives identical output to ... (build_features)
- [ ] 5. pass at `7db780b`: A feed whose file is missing still raises ...
- [ ] 6. pass at `7db780b`: `load_feeds` takes no more than 2 minutes longer ... (load_feeds)
- [ ] 7. fail at `7db780b`: `train_model`, trained on those 37 feeds, gives the ... (train_model)
- [ ] 8. fail at `7db780b`: The unit and slow tests pass. (slow tests)

<details>
<summary>Scripts written for these checks</summary>

`compare_counts.py`, for load_feeds:

````py
import sys

from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()
dev, main = (spark.table(name).groupBy("feed").count() for name in sys.argv[1:3])
differ = dev.join(main.withColumnRenamed("count", "main_count"), "feed", "full").where("count IS DISTINCT FROM main_count")
print("feeds compared:", main.count())
print("feeds whose row count differs:", differ.count())
````

</details>

<details>
<summary>Evidence</summary>

The runs in the table, as RDF triples:

```
<urn:ev:run:db5b48760ae3> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <http://www.w3.org/ns/prov#Activity> .
<urn:ev:run:db5b48760ae3> <urn:ev:proves> "A feed with no source schema loads every row, using the default schema." .
<urn:ev:run:db5b48760ae3> <urn:ev:why> "all 120 rows of a fixture with no schema load" .
<urn:ev:run:db5b48760ae3> <urn:ev:result> "pass" .
<urn:ev:run:db5b48760ae3> <urn:ev:branch> "load-rows" .
<urn:ev:run:db5b48760ae3> <http://www.w3.org/ns/prov#used> <urn:ev:commit:7db780b72cd9e58bf0f290be70191e473150918e> .
<urn:ev:run:db5b48760ae3> <http://www.w3.org/ns/prov#startedAtTime> "2026-12-16T03:10:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> .
<urn:ev:run:db5b48760ae3> <urn:ev:how> "test" .
<urn:ev:run:db5b48760ae3> <urn:ev:test> "tests/test_loader.py::test_no_schema_loads_every_row" .
<urn:ev:run:db5b48760ae3> <urn:ev:exercises> "loads a 120-row fixture feed that has no schema" .
<urn:ev:run:db5b48760ae3> <urn:ev:command> "pytest tests/test_loader.py::test_no_schema_loads_every_row" .
<urn:ev:run:067a8a11e3ad> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <http://www.w3.org/ns/prov#Activity> .
<urn:ev:run:067a8a11e3ad> <urn:ev:proves> "Row counts match main exactly for the 37 feeds that have a source schema." .
<urn:ev:run:067a8a11e3ad> <urn:ev:why> "0 of 37 feeds differ" .
<urn:ev:run:067a8a11e3ad> <urn:ev:result> "pass" .
<urn:ev:run:067a8a11e3ad> <urn:ev:branch> "load-rows" .
<urn:ev:run:067a8a11e3ad> <http://www.w3.org/ns/prov#used> <urn:ev:commit:7db780b72cd9e58bf0f290be70191e473150918e> .
<urn:ev:run:067a8a11e3ad> <http://www.w3.org/ns/prov#startedAtTime> "2026-12-16T03:20:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> .
<urn:ev:run:067a8a11e3ad> <urn:ev:job> "load_feeds" .
<urn:ev:run:067a8a11e3ad> <urn:ev:how> "script" .
<urn:ev:run:067a8a11e3ad> <urn:ev:exercises> "counts each feed's rows in dev and on main" .
<urn:ev:run:067a8a11e3ad> <urn:ev:url> <https://example.com/runs/456> .
<urn:ev:run:067a8a11e3ad> <http://www.w3.org/ns/prov#generated> <urn:ev:table:dev.loads.rows> .
<urn:ev:run:a3acbb4c68d1> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <http://www.w3.org/ns/prov#Activity> .
<urn:ev:run:a3acbb4c68d1> <urn:ev:proves> "`clean.rows` has the same column names, types, and order as main." .
<urn:ev:run:a3acbb4c68d1> <urn:ev:why> "0 of 64 columns differ" .
<urn:ev:run:a3acbb4c68d1> <urn:ev:result> "pass" .
<urn:ev:run:a3acbb4c68d1> <urn:ev:branch> "load-rows" .
<urn:ev:run:a3acbb4c68d1> <http://www.w3.org/ns/prov#used> <urn:ev:commit:7db780b72cd9e58bf0f290be70191e473150918e> .
<urn:ev:run:a3acbb4c68d1> <http://www.w3.org/ns/prov#startedAtTime> "2026-12-16T03:30:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> .
<urn:ev:run:a3acbb4c68d1> <urn:ev:job> "compare_schema" .
<urn:ev:run:a3acbb4c68d1> <urn:ev:how> "job" .
<urn:ev:run:a3acbb4c68d1> <urn:ev:url> <https://example.com/runs/457> .
<urn:ev:run:a3acbb4c68d1> <http://www.w3.org/ns/prov#used> <urn:ev:table:dev.loads.rows> .
<urn:ev:run:75d8aca045c8> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <http://www.w3.org/ns/prov#Activity> .
<urn:ev:run:75d8aca045c8> <urn:ev:proves> "`build_features`, which reads `clean.rows`, gives identical output to main for those 37 feeds." .
<urn:ev:run:75d8aca045c8> <urn:ev:why> "0 rows differ, with no tolerance" .
<urn:ev:run:75d8aca045c8> <urn:ev:result> "pass" .
<urn:ev:run:75d8aca045c8> <urn:ev:branch> "load-rows" .
<urn:ev:run:75d8aca045c8> <http://www.w3.org/ns/prov#used> <urn:ev:commit:7db780b72cd9e58bf0f290be70191e473150918e> .
<urn:ev:run:75d8aca045c8> <http://www.w3.org/ns/prov#startedAtTime> "2026-12-16T03:40:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> .
<urn:ev:run:75d8aca045c8> <urn:ev:job> "build_features" .
<urn:ev:run:75d8aca045c8> <urn:ev:how> "job" .
<urn:ev:run:75d8aca045c8> <urn:ev:url> <https://example.com/runs/458> .
<urn:ev:run:75d8aca045c8> <http://www.w3.org/ns/prov#used> <urn:ev:table:dev.loads.rows> .
<urn:ev:run:75d8aca045c8> <http://www.w3.org/ns/prov#generated> <urn:ev:table:dev.features.rows> .
<urn:ev:run:0db511f9d889> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <http://www.w3.org/ns/prov#Activity> .
<urn:ev:run:0db511f9d889> <urn:ev:proves> "A feed whose file is missing still raises `FileNotFoundError` with the feed's name." .
<urn:ev:run:0db511f9d889> <urn:ev:why> "raises FileNotFoundError and names the feed" .
<urn:ev:run:0db511f9d889> <urn:ev:result> "pass" .
<urn:ev:run:0db511f9d889> <urn:ev:branch> "load-rows" .
<urn:ev:run:0db511f9d889> <http://www.w3.org/ns/prov#used> <urn:ev:commit:7db780b72cd9e58bf0f290be70191e473150918e> .
<urn:ev:run:0db511f9d889> <http://www.w3.org/ns/prov#startedAtTime> "2026-12-16T03:50:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> .
<urn:ev:run:0db511f9d889> <urn:ev:how> "test" .
<urn:ev:run:0db511f9d889> <urn:ev:test> "tests/test_loader.py::test_missing_file_names_the_feed" .
<urn:ev:run:0db511f9d889> <urn:ev:command> "pytest tests/test_loader.py::test_missing_file_names_the_feed" .
<urn:ev:run:ac4df512e2e9> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <http://www.w3.org/ns/prov#Activity> .
<urn:ev:run:ac4df512e2e9> <urn:ev:proves> "`load_feeds` takes no more than 2 minutes longer than main." .
<urn:ev:run:ac4df512e2e9> <urn:ev:why> "42.3 minutes, against 41.8 on main" .
<urn:ev:run:ac4df512e2e9> <urn:ev:result> "pass" .
<urn:ev:run:ac4df512e2e9> <urn:ev:branch> "load-rows" .
<urn:ev:run:ac4df512e2e9> <http://www.w3.org/ns/prov#used> <urn:ev:commit:7db780b72cd9e58bf0f290be70191e473150918e> .
<urn:ev:run:ac4df512e2e9> <http://www.w3.org/ns/prov#startedAtTime> "2026-12-16T04:00:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> .
<urn:ev:run:ac4df512e2e9> <urn:ev:job> "load_feeds" .
<urn:ev:run:ac4df512e2e9> <urn:ev:how> "job" .
<urn:ev:run:ac4df512e2e9> <urn:ev:metric> "load_minutes=42.3,baseline=41.8,lower,max=43.8" .
<urn:ev:run:ac4df512e2e9> <urn:ev:url> <https://example.com/runs/456> .
<urn:ev:run:ad1322fd4755> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <http://www.w3.org/ns/prov#Activity> .
<urn:ev:run:ad1322fd4755> <urn:ev:proves> "`train_model`, trained on those 37 feeds, gives the same predictions as main." .
<urn:ev:run:ad1322fd4755> <urn:ev:why> "Predictions differ from two runs of main in 2.4% and 2.6% of rows. The two runs of main differ from each other in 2.5%. The training data is identical in all three." .
<urn:ev:run:ad1322fd4755> <urn:ev:result> "fail" .
<urn:ev:run:ad1322fd4755> <urn:ev:branch> "load-rows" .
<urn:ev:run:ad1322fd4755> <http://www.w3.org/ns/prov#used> <urn:ev:commit:7db780b72cd9e58bf0f290be70191e473150918e> .
<urn:ev:run:ad1322fd4755> <http://www.w3.org/ns/prov#startedAtTime> "2026-12-16T04:45:31Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> .
<urn:ev:run:ad1322fd4755> <urn:ev:job> "train_model" .
<urn:ev:run:ad1322fd4755> <urn:ev:how> "job" .
<urn:ev:run:ad1322fd4755> <urn:ev:metric> "eval_loss=0.312,baseline=0.313,lower,within=0.005" .
<urn:ev:run:ad1322fd4755> <urn:ev:url> <https://example.com/runs/459> .
<urn:ev:run:ad1322fd4755> <urn:ev:ref:mlflow> <https://example.com/mlflow/runs/7f3a> .
<urn:ev:run:ad1322fd4755> <http://www.w3.org/ns/prov#used> <urn:ev:table:dev.features.rows> .
<urn:ev:run:ad1322fd4755> <http://www.w3.org/ns/prov#generated> <urn:ev:table:dev.models.predictions> .
<urn:ev:run:57e37454fff9> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> <http://www.w3.org/ns/prov#Activity> .
<urn:ev:run:57e37454fff9> <urn:ev:proves> "The unit and slow tests pass." .
<urn:ev:run:57e37454fff9> <urn:ev:why> "Unit tests pass. 41 slow tests pass and 3 fail with ColumnNotFoundError for visit_id. Main fails the same 3 the same way." .
<urn:ev:run:57e37454fff9> <urn:ev:result> "fail" .
<urn:ev:run:57e37454fff9> <urn:ev:branch> "load-rows" .
<urn:ev:run:57e37454fff9> <http://www.w3.org/ns/prov#used> <urn:ev:commit:7db780b72cd9e58bf0f290be70191e473150918e> .
<urn:ev:run:57e37454fff9> <http://www.w3.org/ns/prov#startedAtTime> "2026-12-16T05:00:00Z"^^<http://www.w3.org/2001/XMLSchema#dateTime> .
<urn:ev:run:57e37454fff9> <urn:ev:job> "slow tests" .
<urn:ev:run:57e37454fff9> <urn:ev:how> "test" .
<urn:ev:run:57e37454fff9> <urn:ev:test> "tests, with --slow" .
<urn:ev:run:57e37454fff9> <urn:ev:command> "pytest tests --slow" .
```

</details>
