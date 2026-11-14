#!/usr/bin/env bash
# Runs the eval cases: `evals/claude-plugin-eval.sh [claude plugin eval flags]`, such as `evals/claude-plugin-eval.sh --case 'proves-*' --runs 1`.
# It checks the sandbox with smoke.py first, which costs nothing. `evals/claude-plugin-eval.sh --smoke` does only that.
#
# A session's commands run in a sandbox, so this runs a copy of the plugin from a temp folder, with the commands a case needs in it: the
# mocks of `gh`, `circleci`, `databricks`, `dagster`, `dg`, `mlflow`, and `aws`, and a `git` and a `mktemp` that work there, since
# macOS's own need folders the sandbox denies. blocked answers for the CLIs with no mock. The sandbox hides evals/ from the side with the plugin, and the plugin from the side without it. So the
# commands are in cli/ for one, and in each case's cli/ for the other, which case.yaml's add_dirs lets it read. Both go first on PATH.
# fill_mocks.py writes the GitHub MCP mock's answers.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
work="$(mktemp -d)"
copy="$work/harness-mlops"
mkdir -p "$copy/cli/bin"
rsync -a --exclude .git --exclude outputs --exclude comparison "$here/" "$copy/"
python3 "$copy/evals/fill_mocks.py"
cp "$copy/evals/mocks/mock.py" "$copy/cli/"
cp "$copy/evals/mktemp" "$copy/cli/bin/"
find -L "$copy/evals/mocks" -mindepth 2 -type f -perm -u+x -exec cp {} "$copy/cli/bin/" ';'
real_git="$(type -ap git | grep -v '^/usr/bin/' | head -1 || true)"
real_git="${real_git:-$(xcrun -f git 2>/dev/null || type -P git)}"
# Copies, since a program that finds the hidden cli/ first skips a binary it can't start and stops at a script. A push to a local remote
# starts git-receive-pack by name.
for name in git git-receive-pack git-upload-pack; do cp -L "$real_git" "$copy/cli/bin/$name"; done
"$copy/evals/blocked" "$copy/cli/bin"
path="$copy/cli/bin:$copy/bin"
for case in "$copy"/evals/*/case.yaml; do
  folder="$(dirname "$case")"
  cp -R "$copy/cli" "$folder/cli"
  printf '  add_dirs: [cli]\n' >> "$case"
  path="$path:$folder/cli/bin"
done
rest="$(printf '%s' "$PATH" | tr ':' '\n' | grep -v 'harness-mlops' | paste -sd: -)"
out="$HOME/.local/state/harness-mlops/evals/$(date -u +%Y-%m-%dT%H-%M-%SZ)"
cd "$copy"
export PATH="$path:$rest"
# A session can write the user's config in its own home folder. A grant to read the plugin would let the baseline read it too.
tools=(Edit Write Bash WebFetch WebSearch "Write(~/.config/**)" "Edit(~/.config/**)")
python3 "$copy/evals/smoke.py" "$copy" --case builds-to-the-end-without-me --mocks gh,circleci,databricks,dagster,dg,mlflow,aws --mcp github --web --allow-tools "${tools[@]}"
[ "${1:-}" != --smoke ] || exit 0
claude auth status | grep -q '"loggedIn": true' || { echo "Claude Code isn't signed in, so every run would stop with an error. Run claude, sign in, and run this again." >&2; exit 1; }
# A Mac that sleeps part way through times a run out.
[ "$(uname)" != Darwin ] || caffeinate -ims -w $$ &
mkdir -p "$out"
claude plugin eval . --scaffold --trust-plugin --allow-tools "${tools[@]}" --ablation with-without --no-publish --keep-temp \
  --judge-model sonnet --output-dir "$out" "$@" || code=$?
python3 "$copy/evals/read_traces.py" "$out" > "$out/traces.txt" || true
echo "Results: $out"
exit "${code:-0}"
