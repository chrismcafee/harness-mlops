# Progression model

| | |
|---|---|
| Version | 3 |
| Model | Random forest, 200 trees, scikit-learn 1.4.2 |
| Predicts | The 12-month outcome, with a 90% interval |
| Inputs | `age`, `sex`, `base_a` to `base_e`, `lab_x`, `lab_y` |
| Trained on | The patients of study_01 to study_14, who have an outcome |
| Error | ERROR_HERE, the standard deviation of the out-of-bag error |

A patient with no `lab_y` still gets a prediction. The forest splits on the missing value itself.

## Versions

The version is `model_version` in `config.json`, and every row of `predictions.csv` carries it. A change to the inputs or to the patients the model trains on is a new version, with a row here.

| Version | Change |
|---|---|
| 3 | Trains on study_13 and study_14 |
| 2 | Adds `lab_y` |
| 1 | First release |
