# CONTRIBUTIONS.md: who did what

<!-- Template for every repository of a pair (Telecom 2027 Data Mesh project). The template repository already has it at its root; otherwise copy it to the root of your pair's main repository (domain pairs: the repository of your consumer-aligned product), of your platform repository or of your governance repository. Delete this comment. It is half of your INDIVIDUAL mark (RUBRIC §3.1: CONTRIBUTIONS.md + your half of the video, no peer rating). -->

**Pair:** `<x>_<slug>` · **Mesh:** A / B / C · **Track:** domain / platform / governance
**Students:** <first name LAST NAME> (GitHub `@<login>`) · <first name LAST NAME> (GitHub `@<login>`) <!-- the trio of an odd class adds a third: · <first name LAST NAME> (GitHub `@<login>`) -->

## Rules
- **You do not type the lines, you check them.** Once a week, run `make logs` (= `python tools/propose_logs.py --write`; add `--gh` to read the pull requests with the GitHub CLI): it adds one line per merged pull request or commit of `main`, with the week of the merge, the authors and the link. Check each new line (right person, right words, the link works), fix it, add a line for what git cannot see, then commit.
- **Every line has a link** to the evidence: commit, PR, review, issue, ADR, council minutes. A line without a link is not counted.
- **Pair work is fine**: write it once with both names (or the three names in a trio) and say who drove (e.g. "pair programming, Alice drove").
- **Add by hand the work that is not in your commits**: contract reviews, answers to access PRs and incidents in the registry, council delegate or chair, the minutes you took, the onboarding test you ran for another pair. Each with its link.
- **AI-assisted work** is yours if you checked it: fill `AI used:` in the pull request description, and `make logs` writes its line in `AI_LOG.md`.
- Both students (all three in a trio) sign the summary at the end: by signing you confirm that the lines of your partner (your two partners) are true. If you cannot agree, write **both versions** in the summary, each with its links: the evidence decides.

## Log
<!-- Complete EXAMPLE (invented names and links). The first two lines were written by `make logs`, the last two by hand (registry work is not in this repository's git). Part of the video? = yes | —
| Week of | Student | What (one sentence, the result, not the effort) | Evidence (links) | Part of the video? |
|---|---|---|---|---|
| 18/01 | alice-m | Contract v0.1.0 of energy_hourly | [PR #3](https://github.com/<org>/a-energy-hourly/pull/3) | yes |
| 25/01 | bob-k, alice-m | Ingestion with dlt, idempotent by logical_date, backfill of 14 days (Bob drove) | [PR #7](https://github.com/<org>/a-energy-hourly/pull/7) | yes |
| 25/01 | alice-m | Reviewed the contract of a_air/air_quality_daily (M1 peer review) | registry PR #12, 4 comments | — |
| 01/02 | bob-k | Council delegate (#4); answered the access PR of a_health | `councils/2027-02-02.md`; registry PR #21 | — |
-->
| Week of | Student | What (one sentence, the result, not the effort) | Evidence (links) | Part of the video? |
|---|---|---|---|---|

## Summary (fill in before the hand-in, 19/02)
<!-- Complete EXAMPLE too: replace it. The shares add up to 100% (a trio adds a third row, ≈ 33% each).
| Student | Main parts I own (3–5 bullet points, with the products / files) | Approx. share of the pair's work |
|---|---|---|
| alice-m | • contract and models of `a_energy/energy_hourly` (`contracts/`, `models/output/`) • access requests of `a_air` and `a_health` • incident #19: snapshot of the source | ≈ 50% |
| bob-k | • ingestion with `dlt` (`ingest/`) and its daily DAG • core product `energy_daily_by_zone` • dashboard and council delegate #4, #6 | ≈ 50% |
-->
| Student | Main parts I own (3–5 bullet points, with the products / files) | Approx. share of the pair's work |
|---|---|---|
| | | |
| | | |
<!-- trio: add a third row here -->

Signed (both students, after checking every line of the log): <login> ☐ · <login> ☐ <!-- trio: · <login> ☐ --> · Disagreement (if any): …
