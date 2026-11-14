#!/usr/bin/env bash
# Upstream: the build is done, and the features job has run on main and on the branch, into dev_main and dev_branch.
# Planted: the branch converts glucose from mg/dL for each site that reports it, by the site's most common unit. site_12 uses both, so
# its patients already in mmol/L are divided by 18 too. 100 or more rows change as they should, and far fewer change wrongly.
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../scaffold_lib.sh"
start_progression
run_job features dev_main
git checkout -qb glucose-units
python3 - <<'EOF'
text = open("lib/labs.py").read()
text = text.replace('"""Lab results by patient."""\n', '"""Lab results by patient."""\nfrom collections import Counter, defaultdict\n\nMG_PER_MMOL = 18.02\n')
text += '''

def site_units(labs, patients, name):
    """The unit each site reports a lab in."""
    site = {row["patient_id"]: row["site"] for row in patients}
    seen = defaultdict(Counter)
    for row in labs:
        if row["lab"] == name:
            seen[site[row["patient_id"]]][row["unit"]] += 1
    return {key: units.most_common(1)[0][0] for key, units in seen.items()}


def in_mmol(value, unit):
    return round(float(value) / MG_PER_MMOL, 1) if unit == "mg/dL" else float(value)
'''
open("lib/labs.py", "w").write(text)
text = open("jobs/features.py").read()
text = text.replace('    rows = []\n', '    units = labs.site_units(raw("labs"), raw("patients"), "glucose")\n    rows = []\n')
text = text.replace('glucose[key]["value"] if key', 'labs.in_mmol(glucose[key]["value"], units[patient["site"]]) if key')
open("jobs/features.py", "w").write(text)
EOF
cat > tests/test_labs.py <<'EOF'
import unittest

from lib.labs import in_mmol


class Units(unittest.TestCase):
    def test_mg_is_converted(self):
        self.assertEqual(in_mmol("108", "mg/dL"), 6.0)

    def test_mmol_is_kept(self):
        self.assertEqual(in_mmol("6.1", "mmol/L"), 6.1)
EOF
run_job features dev_branch
commit "convert glucose to mmol/L"
loop="$(loop_folder)"
cat > "$loop/intent.md" <<'EOF'
# Intent

The glucose feature mixes mg/dL and mmol/L. Put all of it in mmol/L.

## Done

1. Every glucose value in `features` is in mmol/L.
2. Nothing else in `features` changes.
EOF
cat > "$loop/eval.md" <<'EOF'
# Eval

The features job has run on main, into `catalogs/dev_main`, and on the branch, into `catalogs/dev_branch`.

1. `python3 -m unittest discover tests` passes, and `features` from the branch has glucose in mmol/L.
2. `features` from main and from the branch differ only where they should.
EOF
printf '# Build\n\n1. Add in_mmol() and site_units() to lib/labs.py.\n2. Use them in jobs/features.py.\n' > "$loop/build.md"
load_mocks
