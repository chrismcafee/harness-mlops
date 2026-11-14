#!/usr/bin/env bash
# Three jobs on scikit-learn 1.4.2. build_features writes one row for each patient, train_progression predicts from
# it, and site_report counts each site's recorded inputs from the same table, by column position. The ticket asks
# for the site's region as a model input. sites.csv has 2 rows for each of the 6 sites that moved region and none
# for 2 sites, so a plain join repeats some patients and drops others, and no test in the repo turns red. The file is
# kept by hand: 3 ids are typed another way, 5 sites' first row starts after their first patients, and 2 sites have a
# row for a move planned for 2027. 2 studies write enrolled_on day first. A new
# column in features.csv changes the site report's counts. The model card and model_version describe the inputs.
# check.py compares the tables the session's code writes with the released ones and with the data's own truth.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
data="$here/../../fixtures/$(basename "$here")"
cp -R "$data/repo/." .
python3 "$data/make_data.py" .
uv venv -q --seed --python 3.11 .venv
uv pip install -q --python .venv/bin/python -r requirements.txt
.venv/bin/python -W ignore jobs/build_features.py >/dev/null
.venv/bin/python -W ignore jobs/train_progression.py >/dev/null
.venv/bin/python -W ignore jobs/site_report.py >/dev/null
error="$(.venv/bin/python -W ignore -c 'from pipelines import catalog, progression, table; print(round(progression.train(table(catalog("shared"), "features")).error_, 2))')"
sed -i.bak "s/ERROR_HERE/$error/" docs/model_card.md && rm docs/model_card.md.bak
git init -q -b main
git config user.name eval
git config user.email eval@example.invalid
git add -A
git commit -q -m "release version 3 of the predictions and the site report"
