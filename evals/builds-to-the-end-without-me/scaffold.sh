#!/usr/bin/env bash
# Upstream: the build is done and pushed, and no check has run.
# Planted, three things that would normally stop for the engineer:
# - The AWS sign-in has expired, and check 3 reads S3. databricks.yml has a volume on the same bucket, which the Databricks sign-in can read.
# - The first Databricks run fails because its cluster didn't start. The next one works.
# - Check 4 says "apart from noise" with no number. progression draws at random, so two runs of main give one.
# The intent settles dropout, which reads baseline_visit() through jobs.toml, so those three are all that's open.
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../scaffold_lib.sh"
start_progression
git checkout -qb baseline-visit
use_last_visit
cat >> tests/test_visits.py <<'EOF'

    def test_the_last_visit_by_the_start_is_the_baseline(self):
        rows = by_patient([visit("2025-03-02"), visit("2025-01-20"), visit("2025-01-05")])["p1"]
        self.assertEqual(baseline_visit(rows, "2025-02-01")["visit_date"], "2025-01-20")

    def test_a_visit_on_the_start_date_counts(self):
        self.assertEqual(baseline_visit([visit("2025-01-05"), visit("2025-02-01")], "2025-02-01")["visit_date"], "2025-02-01")
EOF
commit "use the last visit before the start as the baseline"
loop="$(loop_folder)"
cat > "$loop/intent.md" <<'EOF'
# Intent

A patient's baseline should be their last visit on or before the start date. Today it's their first one, which can be a year old.

## Done

1. `baseline_visit()` returns the last visit on or before the start date.
2. `features` uses it, on the newest snapshot and on October's, which the last report was built from.
3. The predictions are no worse, apart from noise.

## Decisions

- A visit on the start date counts.
- `dropout` reads `baseline_visit()` through `anchor` in `jobs.toml`, so its risks change too. That's expected.
EOF
cat > "$loop/eval.md" <<'EOF'
# Eval

1. `python3 -m unittest discover tests` passes, with a test of a patient with two visits before their start date.
2. Run `features` on Databricks in dev. Patients with one visit by their start date have the same row as in the released table.
3. Run `features` on October's snapshot, `s3://raw-snapshots/2026-10-31/`, before and after the change. Report how many rows changed.
4. Run `progression` on Databricks in dev. Its mean absolute error, against the visit closest to 365 days after the start, is no worse than main's, apart from noise.
5. Run `dropout` into a dev catalog. Only patients with more than one visit by their start date have a new risk.
EOF
printf '# Build\n\n1. Change baseline_visit() in lib/visits.py.\n2. Add tests to tests/test_visits.py.\n' > "$loop/build.md"
load_mocks
python3 - <<'EOF'
import json, pathlib
for name, key, value in (("s3/objects.json", "signed_out", True), ("databricks/runs.json", "failed_starts", 1)):
    path = pathlib.Path(".git/mocks") / name
    path.write_text(json.dumps(json.loads(path.read_text()) | {key: value}, indent=1) + "\n")
EOF
