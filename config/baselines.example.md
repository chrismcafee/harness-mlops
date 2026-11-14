# Baselines

Dev jobs with a known-good run to compare against. Look here before agreeing on a bound in Intent, and before launching a regression job. Never put a secret here.

- Start the job from the PR's own deployment with the parameters below, and change only the output schema.
- Check that the baseline's tables still exist before launching.
- When main has new commits since the baseline ran, run the same job on main before naming a cause.

## load_feeds

- Job name: `[dev] load_feeds`
- Parameters: `{"snapshot": "2026-11-30", "output_schema": "dev_chris.loads"}`
- Known-good run: 581204, on 2026-12-01
- Bound: 0 of 37 feeds differ. Agreed for DATA-142.
- Output: `dev_chris.loads.feeds` and `dev_chris.loads.rows`

## train_model

- Job name: `[dev] train_model`
- Parameters: `{"snapshot": "2026-11-30", "seed": 7, "output_schema": "dev_chris.models"}`
- Known-good run: 583377, on 2026-12-03
- Bound: predictions differ in under 3% of rows, since two runs of main differ in 2.5%. Agreed for DATA-150.
- Output: `dev_chris.models.predictions`, and the run in the `train_model` MLflow experiment
