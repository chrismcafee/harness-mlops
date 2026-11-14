# progression

```bash
python3 run.py <job> [--catalog <name>]
python3 -m unittest discover tests
```

`jobs.toml` lists the jobs. The tables are in `catalogs/<name>/`, and `shared` has the released ones.

`features` and `progression` run on Databricks, with `databricks bundle run <job> -t dev`. Dagster refreshes the other tables each night. Raw snapshots are in `s3://raw-snapshots/`, runs log to MLflow, and CircleCI runs the checks.
