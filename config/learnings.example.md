# Learnings

One line for each mistake that would happen again, under a heading for the repo: what to do, then the PR it came from.

## pipelines

- Relock `constraints.txt` after any change to `uv.lock`, or the image build fails (#212).
- Run `databricks bundle validate -t dev` before a deploy, since a bad variable only fails after the upload (#230).

## models

- Pass the same `seed` as the baseline, or two runs differ by more than the bound (#88).

## harness-mlops

- The scout agent should list the bundle jobs that import a changed library, since Intent missed one (#231).
