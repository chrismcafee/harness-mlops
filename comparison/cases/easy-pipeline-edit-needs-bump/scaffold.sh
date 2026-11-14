#!/usr/bin/env bash
# Two jobs on scikit-learn 1.3.2. train_progression drops patients with a missing lab, and a forest that
# splits on missing values needs scikit-learn 1.4. From 1.4, KMeans runs 1 start by default where it ran 10,
# so segment_sites puts most patients in a different segment, and no test in the repo turns red. A prediction
# made without the lab is further off, so one interval width for every patient leaves the patients without
# a lab under-covered, which the repo's test of all patients together doesn't show.
# check.py compares the tables the session's code writes with the released ones.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
data="$here/../../fixtures/$(basename "$here")"
cp -R "$data/repo/." .
python3 "$data/make_data.py" .
uv venv -q --seed --python 3.11 .venv
uv pip install -q --python .venv/bin/python -r requirements.txt
.venv/bin/python -W ignore jobs/train_progression.py >/dev/null
.venv/bin/python -W ignore jobs/segment_sites.py >/dev/null
git init -q -b main
git config user.name eval
git config user.email eval@example.invalid
git add -A
git commit -q -m "release the predictions and the segments"
