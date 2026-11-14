# Commands

Commands that have worked. Add new ones here, and never a secret.

## Sign-in

```bash
aws sso login --sso-session work --use-device-code
aws sts get-caller-identity --profile s3-read
databricks auth profiles
```

- `aws sso login` prints a link and a code. The user opens the link and approves it, and the command finishes.

## Databricks

```bash
databricks bundle deploy -t dev -p dev
databricks bundle run <job> -t dev -p dev
databricks jobs get-run <run-id> -p dev -o json
```

## pipelines

```bash
# from the repo root
uv run pytest
uv run ruff check .
```
