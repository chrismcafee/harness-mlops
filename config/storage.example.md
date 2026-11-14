# Storage

Catalogs, schemas, volumes, and buckets. Everything is shared unless it's listed under "The user's own".

## Databricks

- `dev_analytics.scratch`: the `ci-deployer` service principal can't read it.
- `/Volumes/dev_analytics/jobs/runs/`: run folders from dev jobs.

## S3

- `s3://artifacts/models/`: released model artifacts. Read only.

## The user's own

- `dev_chris`: personal dev catalog, which a dev deploy writes to.
