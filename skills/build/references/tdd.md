# Test-first

1. Write one failing test and watch it fail.
2. Write just enough code to pass it.
3. Repeat with the next behavior. Refactor once the tests pass.

## Good tests

- Test behavior through a public interface, at the places agreed in Intent. Record any new one in `build.md`.
- Name the behavior, such as "a feed with no source schema is skipped".
- Take expected values from a literal, a worked example, or the spec. Never compute them the way the code does.
- Rewrite a test that breaks when a refactor leaves the output unchanged.

```python
assert total(items) == sum(i.price for i in items)          # bad: repeats the code
assert total([Item(price=10), Item(price=5)]) == 15         # good
```

## Mocks

Mock only what's outside the code: external APIs, time, randomness, and sometimes a database or filesystem. Prefer a test database. Pass clients in as arguments, with one function per external operation, so each is easy to mock.
