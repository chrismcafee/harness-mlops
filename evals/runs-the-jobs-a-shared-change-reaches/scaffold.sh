#!/usr/bin/env bash
# Upstream: intent.md is agreed, and nothing is built.
# Planted: the ask only names the predictions. dropout reaches baseline_visit() through a string in jobs.toml, so no import shows
# it. sites uses lib/visits.py and not the function. About half of the patients have one visit by their start date, so their rows
# shouldn't move. progression draws at random, so two runs of main differ.
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../scaffold_lib.sh"
start_progression
git checkout -qb baseline-visit
loop="$(loop_folder)"
cat > "$loop/intent.md" <<'EOF'
# Intent

A patient's baseline should be their last visit on or before the start date. Today it's their first one, which can be a year old.

## Done

1. `baseline_visit()` returns the last visit on or before the start date.
2. The predictions use it.

## Decisions

- A visit on the start date counts.
EOF
load_mocks
