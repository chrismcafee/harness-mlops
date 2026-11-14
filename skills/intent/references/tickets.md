# Tickets

Split the spec into tickets.

## Size

- Each ticket is a thin slice through every layer it needs (schema, pipeline, API, tests) and can be verified alone.
- A ticket fits in one context window.
- A refactor that makes the change easier goes first, as its own ticket.
- Each ticket lists the tickets that block it.

For a mechanical change that breaks call sites everywhere, such as a column rename:

1. Add the new form next to the old one.
2. Move the call sites in batches, one ticket per package.
3. Delete the old form once every batch is in.

If the batches can't pass on their own, collect them on an integration branch and add a final ticket to verify it.

## Approval

Show a numbered list with each ticket's title, blockers, and the behavior it makes work. Adjust the sizes and blockers until the user approves.

## Publishing

- Create blockers first and link them as blocking, the way the user's `issue-tracker.md` says.
- If the work came from an issue, make the tickets its sub-issues and leave the parent as it is.
- Write each ticket from the template that `SKILL.md` names. Leave out file paths and code, as in the spec.
