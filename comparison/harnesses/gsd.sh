#!/usr/bin/env bash
# GSD Core 1.25.0, open-gsd/gsd-core.
# Installs: a clone of its prebuilt plugin, at a pinned commit
# Starts with: /gsd-core:gsd-quick, then the case's prompt. GSD needs a project in the repo, so a /gsd-core:gsd-new-project session sets one up
# first. Every run starts from what that left, and its cost is recorded apart
# Its skills and agents include their workflows from ~/.claude/gsd-core, where its installer puts them, so the run's home folder gets that folder
clone https://github.com/open-gsd/gsd-core.git 1b9e6e43ea20dc12dcc80be4b890da8fc7ea3f2a
plugin_dir="$folder"
entry=/gsd-core:gsd-quick
home_files="gsd-core:.claude/gsd-core"
setup_prompt="/gsd-core:gsd-new-project --auto This repo already has code. Set the project up from what's in the repo, skip the research, and use your defaults for every setting. Stop once the roadmap is written. Leave the repo's own files as they are, and don't open a PR."
