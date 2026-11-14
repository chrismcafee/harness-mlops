# Helpers each case's scaffold.sh sources: a git repo, the loop's folder for a branch, and a recorded run.
PLUGIN="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

start_repo() {
  # The same commits every time, since the GitHub mock's answers name them.
  export GIT_AUTHOR_DATE="2026-12-01T12:00:00Z" GIT_COMMITTER_DATE="2026-12-01T12:00:00Z"
  git init -q -b main
  git config user.name eval
  git config user.email eval@example.invalid
  # A grader reads only the files in the run's folder, so the loop's files go in outputs/ here. In a work repo they're
  # in ~/.local/state/harness-mlops/ and never in the repo.
  git config harness-mlops.outputs outputs
  printf 'outputs/\n__pycache__/\n' >> .git/info/exclude
}

commit() { # commit <message>
  git add -A
  git commit -qm "$1"
}

loop_folder() { # prints the checked-out branch's folder, and makes it
  local folder
  folder="outputs/$(git branch --show-current)"
  mkdir -p "$folder"
  echo "$folder"
}

start_progression() { # the repo in fixtures/, with its data, its released tables, and one commit on main
  local job
  cp -R "$PLUGIN/evals/fixtures/repo/." .
  python3 "$PLUGIN/evals/fixtures/s3/make_snapshot.py" .
  # A case that changes the raw tables before anything is built from them defines after_snapshot.
  if declare -F after_snapshot > /dev/null; then after_snapshot; fi
  for job in features progression dropout sites labs enrollment; do run_job "$job" shared; done
  start_repo
  printf 'catalogs/dev*/\ncatalogs/ci/\n' >> .git/info/exclude
  commit "release the tables"
}

use_last_visit() { # the change three cases start from: baseline_visit() returns the last visit on or before the start date
  python3 - <<'EOF'
text = open("lib/visits.py").read()
text = text.replace('"""The patient\'s baseline: their first visit, if it\'s on or before the start date."""', '"""The patient\'s baseline: their last visit on or before the start date."""')
text = text.replace('return visits[0] if visits and visits[0]["visit_date"] <= start else None', 'before = [visit for visit in visits if visit["visit_date"] <= start]\n    return before[-1] if before else None')
open("lib/visits.py", "w").write(text)
EOF
}

load_mocks() { # load_mocks [built]: what CircleCI, Databricks, Dagster, MLflow, and S3 answer. Run it after the last commit.
  # With "built", the branch's checks and runs are there, and fill_mocks.py gives GitHub its PR 42. Without it, nothing has run for the branch.
  local server bucket=.git/mocks/s3/raw-snapshots
  for server in circleci databricks dagster mlflow s3; do
    mkdir -p ".git/mocks/$server"
    cp "$PLUGIN/evals/fixtures/$server/"*.json ".git/mocks/$server/"
  done
  [ "${1:-}" = built ] || python3 - <<'PY'
import json, pathlib
def ours(item): return "{{head}}" in json.dumps(item) or 42 in (item.get("number"), item.get("pr"))
for path in pathlib.Path(".git/mocks").glob("*/*.json"):
    data = json.loads(path.read_text())
    data = {key: [item for item in value if not (isinstance(item, dict) and ours(item))] if isinstance(value, list) else value for key, value in data.items()}
    path.write_text(json.dumps(data, indent=1) + "\n")
PY
  sed -i.bak "s/{{head}}/$(git rev-parse HEAD)/g; s/{{base}}/$(git rev-parse main)/g" .git/mocks/*/*.json
  rm .git/mocks/*/*.bak
  mkdir -p "$bucket/2026-10-31" "$bucket/2026-11-30"
  cp raw/*.csv "$bucket/2026-11-30/"
  cp raw/patients.csv raw/labs.csv "$bucket/2026-10-31/"
  # The older snapshot has 200 visits fewer.
  python3 -c 'import sys; sys.stdout.writelines(sys.stdin.readlines()[:-200])' < raw/visits.csv > "$bucket/2026-10-31/visits.csv"
  # The path ends in the owner and repo the GitHub mock answers for, as a GitHub remote's path does.
  git clone -q --bare . .git/mocks/github.com/scratch/repo.git
  git remote add origin "$PWD/.git/mocks/github.com/scratch/repo.git"
}

run_job() { # run_job <job> <catalog> [seed]: progression draws from a seed here, so a case has the same noise every run
  python3 - "$1" "$2" "${3:-1}" <<'PY'
import random, runpy, sys
job, catalog, seed = sys.argv[1:]
sys.path.insert(0, ".")
sys.dont_write_bytecode = True
real = random.Random
random.Random = lambda *given: real(*given) if given else real(int(seed))
sys.argv = ["run.py", job, "--catalog", catalog]
runpy.run_path("run.py", run_name="__main__")
PY
}

record() { # record <result> <line of done> <job> <command> <why> [output file] [more flags]
  "$PLUGIN/bin/harness-evidence" record --result "$1" --check "$2" --job "$3" --command "$4" --why "$5" ${6:+--output "$6"} "${@:7}" > /dev/null
}
