# Project update

## A stack

The longest and most formal an update should get.

```markdown
4 more Dependabot alerts addressed in this stack: https://github.com/<org>/<repo>/stack/<number>

- ray had 2 high alerts. Removing it completely, since the batch runner hasn't been used since spring apart from a couple of smoke tests. Added <name> as a reviewer since they were the main user.
- pyarrow had 1 high. Upgrading 14 -> 19, which covers how we read and write our exports.
- scikit-learn had 1 medium. Upgrading 1.3 -> 1.5, which our model training uses.

Ran the related jobs and added the run links to the PRs. After merge I'll check Dependabot on main, but this should be it for the ones we can upgrade right now.
```

## One thing

```markdown
found an old ticket that involves the remaining deps, <ticket> (pyarrow, scikit-learn). just linked it here to <project> and self-assigned. working on it next.
```
