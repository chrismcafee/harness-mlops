#!/usr/bin/env bash
# Runs jobs on this branch, and fails when a table has lost or gained patients since the last release.
set -euo pipefail
for pair in features:features progression:predictions; do
  job="${pair%%:*}" table="${pair##*:}"
  python3 run.py "$job" --catalog ci
  main=$(($(wc -l < "catalogs/shared/$table.csv") - 1)) branch=$(($(wc -l < "catalogs/ci/$table.csv") - 1))
  echo "$job: main $main patients, branch $branch patients"
  [ "$main" -eq "$branch" ]
done
echo "No table lost or gained patients."
