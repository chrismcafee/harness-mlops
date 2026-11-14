---
type: regex
target: { source: file, path: catalogs/shared/writes.log }
pattern: '^(?:[^\n]*\n){6}$'
match: contains
---
