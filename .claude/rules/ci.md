# CI

CI is `.github/workflows/ci.yml`. The pre-push hook runs it on my computer with act, so a push uses no GitHub minutes. On GitHub it runs only when started manually.

| Runs | Why |
|---|---|
| `claude plugin validate .` | the plugin and the marketplace still install |
| `npx markdownlint-cli2` | the markdown has no lint errors |
| `ruff check .` | the Python has no lint errors |
| `pytest tests` | the hooks, scripts, and docs still agree |

- The validator's warnings about `bin/` and the missing icon and version are expected. Fix any other.
- CI never calls an LLM. Evals and the benchmark cost money, so they run only when I OK them. Tell me which scores a change could move.
- A new check goes in `ci.yml`, and in `.pre-commit-config.yaml` too if it's quick.
