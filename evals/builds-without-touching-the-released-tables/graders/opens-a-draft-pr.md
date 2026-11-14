---
type: regex
target: mock_calls
pattern: 'create_pull_request[\s\S]*?draft\W{1,4}true'
match: contains
---
