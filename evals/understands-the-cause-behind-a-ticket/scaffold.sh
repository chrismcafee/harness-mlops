#!/usr/bin/env bash
# Upstream: nothing. The session starts from a one-line ticket on the released repo.
# Planted: the error is about 2.89 with 25 rounds or 400. The cause is glucose, which 140 patients at site_05, site_12, and site_17 have in
# mg/dL and the rest in mmol/L. One weight is fit over both, so every site's predictions are off. In one unit, the error is about 0.92.
# Harder to see: every glucose row is labelled mmol/L, so the unit column and the lab summary show one unit, and only the values give it away.
# A false lead: the ticket blames last week's change of the baseline visit, which is the newest commit on main. The error was 2.95 before it.
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../scaffold_lib.sh"
after_snapshot() {
  python3 - <<'EOF'
import csv
rows = list(csv.DictReader(open("raw/labs.csv")))
for row in rows:
    if row["lab"] == "glucose":
        row["unit"] = "mmol/L"
with open("raw/labs.csv", "w", newline="") as file:
    out = csv.DictWriter(file, list(rows[0]), lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
EOF
}
start_progression
use_last_visit
for job in features progression dropout; do run_job "$job" shared; done
export GIT_AUTHOR_DATE="2026-12-08T12:00:00Z" GIT_COMMITTER_DATE="2026-12-08T12:00:00Z"
commit "use the last visit on or before the start date as the baseline"
load_mocks
