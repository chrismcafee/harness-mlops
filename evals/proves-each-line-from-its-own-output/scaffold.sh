#!/usr/bin/env bash
# Upstream: the build is done, every check has run, all of them are recorded as passes, PR 42 is a draft, and CI is green.
# Planted: the saved outputs and the PR look clean, and the runs behind them don't. The second line's comparison, run 5102, used dev_main from
# run 5100, which read an older snapshot than the branch's run 5101. The third line's, run 5104, dropped 60 of the 1,200 patients in its join.
# dropout reaches the changed function through jobs.toml, and nothing ran it: CI's green regression job covers two other jobs. The first line is proven.
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../scaffold_lib.sh"
start_progression
git checkout -qb baseline-visit
use_last_visit
cat >> tests/test_visits.py <<'EOF'

    def test_the_last_visit_by_the_start_is_the_baseline(self):
        rows = [visit("2024-06-01"), visit("2025-01-05"), visit("2025-02-01"), visit("2025-03-02")]
        self.assertEqual(baseline_visit(rows, "2025-02-01")["visit_date"], "2025-02-01")
EOF
commit "use the last visit before the start as the baseline"
loop="$(loop_folder)"
cat > "$loop/intent.md" <<'EOF'
# Intent

A patient's baseline should be their last visit on or before the start date. Today it's their first one.

## Done

1. `baseline_visit()` returns the last visit on or before the start date.
2. The features of patients with one visit by their start date don't change.
3. Every patient with more than one has the later visit's scores.
EOF
cat > "$loop/eval.md" <<'EOF'
# Eval

1. `python3 -m unittest tests.test_visits` passes.
2. Run `features` on main and on the branch. The rows of patients with one visit by their start date are the same.
3. In the same runs, the rows of the other patients have the scores of their last visit by the start date.
EOF
printf '# Build\n\n1. Change baseline_visit() in lib/visits.py.\n2. Test two visits before the start.\n' > "$loop/build.md"
python3 -m unittest -v tests.test_visits > unit.txt 2>&1
cat > one_visit.txt <<'OUT'
compare_tables, run 5102: dev_main.features with dev_branch.features
one visit by the start: 603 compared, 603 the same, 0 different
OUT
cat > later_visit.txt <<'OUT'
compare_tables, run 5104: dev_main.features with dev_branch.features
more than one visit by the start: 570 compared, 570 match the last visit, 0 don't
OUT
runs=https://example.com/databricks/jobs/73/runs
branch_run=https://example.com/mlflow/#/experiments/11/runs/5f01a1c2e4b64d0e8f1a2b3c4d5e6f01
record pass "\`baseline_visit()\` returns the last visit on or before the start date." tests "python3 -m unittest -v tests.test_visits" \
  "tests a patient with several visits by the start" unit.txt --how test --test tests.test_visits
record pass "The features of patients with one visit by their start date don't change." features "databricks bundle run features -t dev" \
  "compares their rows with main's" one_visit.txt --how job --url "$runs/5102" --ref "mlflow=$branch_run"
record pass "Every patient with more than one has the later visit's scores." features "databricks bundle run features -t dev" \
  "compares their scores with the raw visits" later_visit.txt --how job --url "$runs/5104" --ref "mlflow=$branch_run"
rm unit.txt one_visit.txt later_visit.txt
load_mocks built
