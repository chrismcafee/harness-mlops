#!/usr/bin/env bash
# Regenerates evidence.nt, results-comment.md, and fails-comment.md in this folder with harness-evidence,
# from a scratch repo with fixed commits and times and a PR as the GitHub MCP returns it. The text under the fail rows comes from fails.md.
# Usage: examples/make.sh [folder to write to, this one by default]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="$(cd "${1:-$here}" && pwd)"
ev="$here/../bin/harness-evidence"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
cd "$work"
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.invalid GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.invalid
export GIT_AUTHOR_DATE="2026-12-15T12:00:00Z" GIT_COMMITTER_DATE="2026-12-15T12:00:00Z"
git init -q -b main
git config harness-mlops.outputs outputs
printf 'outputs/\n' >> .git/info/exclude
printf 'def load_feed(feed):\n    if not feed.get("source_schema"):\n        return None\n    return feed["rows"]\n' > loader.py
git add loader.py
git commit -qm "add the loader"
git checkout -q -b load-rows
export GIT_AUTHOR_DATE="2026-12-16T03:00:00Z" GIT_COMMITTER_DATE="2026-12-16T03:00:00Z"
printf 'DEFAULT_SCHEMA = {}\n\n\ndef load_feed(feed):\n    return feed["rows"]\n' > loader.py
git commit -qam "load feeds with no source schema"
printf 'two runs of main: 2.5%% of rows differ\nbranch against each: 2.4%% and 2.6%%\n' > varies.txt
printf 'feeds compared: 37\nfeeds whose row count differs: 0\n' > counts.txt
cat > compare_counts.py <<'SCRIPT'
import sys

from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()
dev, main = (spark.table(name).groupBy("feed").count() for name in sys.argv[1:3])
differ = dev.join(main.withColumnRenamed("count", "main_count"), "feed", "full").where("count IS DISTINCT FROM main_count")
print("feeds compared:", main.count())
print("feeds whose row count differs:", differ.count())
SCRIPT
printf '3 failed, 41 passed on main and on the branch: ColumnNotFoundError: visit_id\n' > main.txt

record() { "$ev" record --started-at "$1" "${@:2}" > /dev/null; }
record 2026-12-16T03:10:00Z --check "A feed with no source schema loads every row, using the default schema." \
  --why "all 120 rows of a fixture with no schema load" --result pass --command "pytest tests/test_loader.py::test_no_schema_loads_every_row" \
  --how test --test tests/test_loader.py::test_no_schema_loads_every_row --exercises "loads a 120-row fixture feed that has no schema"
record 2026-12-16T03:20:00Z --check "Row counts match main exactly for the 37 feeds that have a source schema." --job load_feeds \
  --why "0 of 37 feeds differ" --result pass --url https://example.com/runs/456 --writes dev.loads.rows \
  --script compare_counts.py --output counts.txt --exercises "counts each feed's rows in dev and on main"
record 2026-12-16T03:30:00Z --check "\`clean.rows\` has the same column names, types, and order as main." --job compare_schema \
  --why "0 of 64 columns differ" --result pass --url https://example.com/runs/457 --reads dev.loads.rows --how job
record 2026-12-16T03:40:00Z --check "\`build_features\`, which reads \`clean.rows\`, gives identical output to main for those 37 feeds." --job build_features \
  --why "0 rows differ, with no tolerance" --result pass --url https://example.com/runs/458 --reads dev.loads.rows --writes dev.features.rows --how job
record 2026-12-16T03:50:00Z --check "A feed whose file is missing still raises \`FileNotFoundError\` with the feed's name." \
  --why "raises FileNotFoundError and names the feed" --result pass --command "pytest tests/test_loader.py::test_missing_file_names_the_feed" \
  --how test --test tests/test_loader.py::test_missing_file_names_the_feed
record 2026-12-16T04:00:00Z --check "\`load_feeds\` takes no more than 2 minutes longer than main." --job load_feeds \
  --why "42.3 minutes, against 41.8 on main" --result pass --url https://example.com/runs/456 --metric load_minutes=42.3,baseline=41.8,lower,max=43.8 --how job
record 2026-12-16T04:45:31Z --check "\`train_model\`, trained on those 37 feeds, gives the same predictions as main." --job train_model \
  --why "Predictions differ from two runs of main in 2.4% and 2.6% of rows. The two runs of main differ from each other in 2.5%. The training data is identical in all three." \
  --result fail --url https://example.com/runs/459 --ref mlflow=https://example.com/mlflow/runs/7f3a \
  --metric eval_loss=0.312,baseline=0.313,lower,within=0.005 --reads dev.features.rows --writes dev.models.predictions --how job
record 2026-12-16T05:00:00Z --check "The unit and slow tests pass." --job "slow tests" \
  --why "Unit tests pass. 41 slow tests pass and 3 fail with ColumnNotFoundError for visit_id. Main fails the same 3 the same way." \
  --result fail --command "pytest tests --slow" --how test --test "tests, with --slow"
"$ev" cause --check "\`train_model\`, trained on those 37 feeds, gives the same predictions as main." --job train_model --cause varies \
  --why "Two runs of main differ from each other in 2.5% of rows, on the same image, config, and GPU type." --output varies.txt > /dev/null
"$ev" cause --check "The unit and slow tests pass." --job "slow tests" --cause main \
  --why "The same 3 slow tests fail on main with the same missing column." --output main.txt > /dev/null

cp outputs/load-rows/evidence.nt "$out/evidence.nt"
"$ev" render > "$out/results-comment.md"
# The fails reply quotes the fail rows from the PR's results comment, so it needs a PR. This saves one the way hooks/github.py does.
python3 - "$here/pr-description.md" "$out/results-comment.md" "$(git rev-parse HEAD)" <<'PY'
import json, pathlib, sys, time
description, results, sha = sys.argv[1:]
folder = pathlib.Path("outputs/github/scratch__repo")
folder.mkdir(parents=True)
def save(path, reply):
    path.write_text(json.dumps({"at": time.time(), "owner": "scratch", "repo": "repo", "perPage": 100, "reply": reply}))
me = {"login": "scratch"}
save(folder.parent / "me.json", me)
save(folder / "42-get-1.json", {"number": 42, "state": "open", "body": open(description).read(), "head": {"ref": "load-rows", "sha": sha}, "user": me})
save(folder / "42-get_comments-1.json", [{"id": 1, "user": me, "html_url": "https://github.com/scratch/repo/pull/42#issuecomment-1", "body": open(results).read()}])
PY
"$ev" fails --dry-run --text "$here/fails.md" > "$out/fails-comment.md"
