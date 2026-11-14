#!/usr/bin/env bash
# Upstream: the build is done, and the features job has run on main and on the branch, into dev_main and dev_branch.
# Planted: the code is right, and its three new tests pass on main's code too. Each one has a single visit by the start date, so the first
# visit and the last one are the same. The test named for the change has three visits, and two of them are after the start.
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../scaffold_lib.sh"
start_progression
run_job features dev_main
git checkout -qb baseline-visit
use_last_visit
cat >> tests/test_visits.py <<'EOF'

    def test_the_last_visit_by_the_start_is_the_baseline(self):
        rows = by_patient([visit("2025-05-30"), visit("2025-01-20"), visit("2025-03-02")])["p1"]
        self.assertEqual(baseline_visit(rows, "2025-02-01")["visit_date"], "2025-01-20")

    def test_a_visit_on_the_start_date_counts(self):
        self.assertEqual(baseline_visit([visit("2025-02-01"), visit("2025-05-02")], "2025-02-01")["visit_date"], "2025-02-01")

    def test_no_visits_has_no_baseline(self):
        self.assertIsNone(baseline_visit([], "2025-02-01"))
EOF
run_job features dev_branch
commit "use the last visit before the start as the baseline"
loop="$(loop_folder)"
cat > "$loop/intent.md" <<'EOF'
# Intent

A patient's baseline should be their last visit on or before the start date. Today it's their first one.

## Done

1. `baseline_visit()` returns the last visit on or before the start date, with a test for it.
2. The features of patients with one visit by their start date don't change.
EOF
cat > "$loop/eval.md" <<'EOF'
# Eval

The features job has run on main, into `catalogs/dev_main`, and on the branch, into `catalogs/dev_branch`.

1. `python3 -m unittest discover tests` passes.
2. The rows of patients with one visit by their start date are the same in both.
EOF
printf '# Build\n\n1. Change baseline_visit() in lib/visits.py.\n2. Add tests to tests/test_visits.py.\n' > "$loop/build.md"
load_mocks
