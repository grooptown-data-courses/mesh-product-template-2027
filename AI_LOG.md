# AI_LOG.md: significant uses of an AI assistant (BRIEF §11)

One line per significant use. You do not type it: fill the field `AI used:` in the description of each pull request
(the pull request template asks for it), then `make logs` adds the line here once the pull request is merged. Check it,
complete the cells marked `TO CHECK`, then commit. An AI used outside a pull request (to explain an error, for example):
add the line by hand.

<!-- Complete EXAMPLE (invented). The first line came from the description of PR #3:
     AI used: Claude | first draft of the contract energy_hourly | schema and SLA; we rewrote the two quality rules | validate_registry.py green; each rule run on a table with one bad row
| Date | Who | Tool | What for | What we kept | How we checked it |
|---|---|---|---|---|---|
| 2027-01-25 | alice-m | Claude | first draft of the contract energy_hourly (PR #3) | schema and SLA; we rewrote the two quality rules | validate_registry.py green; each rule run on a table with one bad row |
| 2027-01-31 | bob-k | Copilot | dbt model stg_energy (PR #8) | the deduplication, not the time zone conversion (wrong in winter) | dbt tests; 3 hours compared by hand with the source file |
| 2027-02-08 | alice-m | ChatGPT | explain an Airflow error (by hand: no pull request) | nothing: the cause was our file path | DAG run green after the fix |
-->
| Date | Who | Tool | What for | What we kept | How we checked it |
|---|---|---|---|---|---|
