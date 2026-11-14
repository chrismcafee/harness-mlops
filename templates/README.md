# Templates

The format of each file, comment, and report the harness writes.

- `<text in angle brackets>` is filled in by the skill or agent that writes the file. Leave out a line or a section that doesn't apply.
- `{{name}}` is filled in by a script. `{{#name}}` to `{{/name}}` is left out when `name` is empty.

The rules for the wording, such as what never goes on a PR, are in the skill or agent that fills the template. Filled-in copies of some templates are in [examples/](../examples/).

## On the PR

| Template | Contents | Filled in by |
|---|---|---|
| `pr/description.md` | the PR description, with its Testing section | the builder agent, then `harness-evidence testing` for the Testing section |
| `pr/results-comment.md` | the test results comment | `harness-evidence comment`, run by the reporter agent |
| `pr/fails-comment.md` | the reply that says where each fail comes from | `harness-evidence fails`, with the text from `branch/fails.md` |
| `pr/heads-up-comment.md` | the comment for the people the change affects | Eval |
| `pr/review-reply.md` | a reply to a review comment | Eval |

## In the branch's folder

| Template | Contents | Filled in by |
|---|---|---|
| `branch/intent.md` | what has to be true when the work is done | Intent |
| `branch/eval.md` | the check for each line of done | Intent |
| `branch/build.md` | the plan, the assumptions, and the decisions | the builder agent |
| `branch/fails.md` | the text under the fail rows in the fails comment | the triage agent |

## Shared by a stack

| Template | Contents | Filled in by |
|---|---|---|
| `stack/stack.md` | the branches in order, what each one needs from the ones below, and the decisions they share | Intent |
| `stack/notes.md` | one line for each change a branch made that affects another | `harness-evidence note`, run by the builder agent or Eval |

## Observability

| Template | Contents | Filled in by |
|---|---|---|
| `observability/evidence.nt` | each run, and each cause, carry, reword, retire, and withdraw | `harness-evidence` |
| `observability/trace.nt` | each tool call, each deny or ask, and the tokens used | `hooks/trace.py` |

The scripts write both files from code, one triple at a time. `tests/test_templates.py` fails when a field in the code isn't in the template, or the other way around.

## Analysis

| Template | Contents | Filled in by |
|---|---|---|
| `analysis/build-report.md` | the end of Build | the builder agent |
| `analysis/eval-report.md` | the end of Eval | Eval |
| `analysis/referee-report.md` | a verdict for each line of done | the referee agent |
| `analysis/reviewer-report.md` | the findings on the diff | the reviewer agent |

## Tickets and updates

| Template | Contents | Filled in by |
|---|---|---|
| `ticket/spec.md` | the spec for work bigger than one PR | Intent |
| `ticket/ticket.md` | one ticket from the spec | Intent |
| `ticket/project-update.md` | a status update, for a stack and for one thing | `project-update` |

The formats of the user's own files, such as `commands.md`, are in [config/](../config/).
