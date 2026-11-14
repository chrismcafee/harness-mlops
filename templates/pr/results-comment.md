## Test results

{{note}}

{{count}}

{{decided}}

{{ran_from}}

{{at}}

{{#runs}}
| # | Check |{{#jobs}} Job |{{/jobs}} Checked by | What the run showed | Run |{{#commits}} Commit |{{/commits}} Result |
|---|---|{{#jobs}}---|{{/jobs}}---|---|---|{{#commits}}---|{{/commits}}---|
{{runs}}

{{stands}}

{{carried}}

{{behind}}

{{#metrics}}
### Metrics

| Run | Metric | Baseline | Value | Change | Reads | Bound |
|---|---|---|---|---|---|---|
{{metrics}}
{{/metrics}}

{{#signoff}}
### Sign-off

For the author to tick on GitHub after opening the run or output behind the row with that number. A new run of a check clears its box.

{{signed}}

{{signoff}}
{{/signoff}}

{{#scripts}}
<details>
<summary>Scripts written for these checks</summary>

{{scripts}}

</details>
{{/scripts}}

<details>
<summary>Evidence</summary>

The runs in the table, as RDF triples:

```
{{triples}}
```

</details>
{{/runs}}
