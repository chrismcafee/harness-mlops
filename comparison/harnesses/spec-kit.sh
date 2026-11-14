#!/usr/bin/env bash
# Spec Kit 1.5.1, github/spec-kit.
# Installs: its CLI, in a virtualenv. `specify init` then writes the skills and files a project gets from it
# Installs: its bug extension too, which is its process for a repair: assess, fix, test, each a command a person runs in turn
# Starts with: /spec-kit:speckit-bug-assess, then the case's prompt, then its next two commands by name
if [ ! -x "$folder/bin/specify" ]; then
  uv venv -q --python 3.13 "$folder"
  uv pip install -q --python "$folder/bin/python" "git+https://github.com/github/spec-kit.git@v1.5.1"
fi
setup="$folder/bin/specify init --here --force --non-interactive --integration claude --script sh --extension bug"
entry=/spec-kit:speckit-bug-assess
then="When the assessment is written, run /spec-kit:speckit-bug-fix for it, and then /spec-kit:speckit-bug-test."
if [ "$kind" = feature ]; then
  # A feature takes its core process: specify, plan, tasks, implement.
  entry=/spec-kit:speckit-specify
  then="When the spec is written, run /spec-kit:speckit-plan, then /spec-kit:speckit-tasks, and then /spec-kit:speckit-implement."
fi
