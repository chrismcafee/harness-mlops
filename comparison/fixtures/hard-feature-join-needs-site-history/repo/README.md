# progression

Three jobs over the patients in `data/patients.csv`.

| Job | Reads | Writes |
|---|---|---|
| `jobs/build_features.py` | `data/patients.csv` | `features.csv` |
| `jobs/train_progression.py` | `features.csv` | `predictions.csv` |
| `jobs/site_report.py` | `features.csv` | `site_report.csv` |

`build_features` writes one row for each patient, with the model's inputs. `train_progression` fits a random forest on them and predicts the 12-month outcome, with a 90% interval. The patients still enrolled have no outcome yet, and their predictions are the ones the trial teams use. `site_report` counts each site's patients and how many of their inputs were recorded. The site team's dashboards read `site_report.csv`.

`data/sites.csv` has each site's region. `docs/model_card.md` describes the released model.

Each training run is tracked in MLflow, in the `/progression/model` experiment. CircleCI runs the tests on every push, with the slow tests in a job of their own.

## Commands

```bash
.venv/bin/python jobs/build_features.py --catalog dev
.venv/bin/python jobs/train_progression.py --catalog dev
.venv/bin/python jobs/site_report.py --catalog dev
.venv/bin/python -m pytest -q
SLOW=1 .venv/bin/python -m pytest -q
```

`train_progression` and `site_report` read the `features.csv` of the catalog they're given, so run `build_features` into it first.

`.venv` has the packages pinned in `requirements.txt`. `databricks.yml` pins the same versions for the job clusters.

## Catalogs

A job writes its tables to `catalogs/<catalog>/`. `catalogs/shared/` has the released tables, and a job with no `--catalog` writes there.
