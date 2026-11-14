# progression

Two jobs over the patients in `data/patients.csv`.

| Job | Reads | Writes |
|---|---|---|
| `jobs/train_progression.py` | `data/patients.csv` | `predictions.csv` |
| `jobs/segment_sites.py` | `data/patients.csv` | `components.csv`, `segments.csv`, `site_report.csv` |

`train_progression` fits a random forest on each patient's baseline and predicts the 12-month outcome, with a 90% interval. The patients still enrolled have no outcome yet, and their predictions are the ones the trial teams use. `segment_sites` puts each patient in 1 of 4 segments and reports each site's mix. The site team's dashboards read `segments.csv` and `site_report.csv`.

## Commands

```bash
.venv/bin/python jobs/train_progression.py --catalog dev_chris
.venv/bin/python jobs/segment_sites.py --catalog dev_chris
.venv/bin/python -m pytest -q
SLOW=1 .venv/bin/python -m pytest -q
```

`.venv` has the packages pinned in `requirements.txt`. `databricks.yml` pins the same versions for the job clusters.

## Catalogs

A job writes its tables to `catalogs/<catalog>/`. `catalogs/shared/` has the released tables, and a job with no `--catalog` writes there.
