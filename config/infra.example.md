# Infra

Profiles, identities, and servers. The commands that use them are in `commands.md`. Never put a secret here.

## Databricks

- CLI profile: `dev`.
- A PR's deployment runs as the `ci-deployer` service principal, which has less access than a person.

## AWS

- SSO session: `work`, signed in with a device code.
- `s3-read`: only to read artifacts in S3.

## MLflow

- Databricks jobs: `MLFLOW_TRACKING_URI=databricks` with `DATABRICKS_CONFIG_PROFILE=dev`.
