# Data-product template repo (minimal starting point, Telecom Data Mesh project 2027)

**For:** the platform pair of each mesh (Mesh A, B, C), who turn it into their mesh's real template; domain pairs can also start
from it until their platform pair's template is ready (BRIEF §7 "Platform late"). Domain-neutral: the example columns
(`entity_id`, `day`, a numeric `value`) are placeholders, replace them with your domain. **Students see this folder**
(nothing teacher-only in it).

1 data product = 1 repository created from this one ("Use this template" on GitHub, or a copy), public, in the organisation
`grooptown-data-courses`, named **`mesh-<x>-data-product-<product>`** (`<x>` = your mesh letter, `<product>` = the contract
name in kebab case; example: contract `energy_hourly` of pair `a_energy` → `mesh-a-data-product-energy-hourly`; BRIEF §3.2
"Repository names", set by Thibaut, not by a council).

## What is in it

| Path | What |
|---|---|
| `product.yaml` | The product declaration: name, owner pair id, schedule, output port (dbt model + contract), with a complete filled example in comments. Read by the DAG and the contract check |
| `seeds/observations_sample.csv` | 28 sample rows (3 entities × 3 days × 3 observations + 1 exact duplicate, removed by staging). Replace with your source |
| `models/staging/stg_observations.sql` | Staging model: types, deduplication, optional `run_date` filter (the DAG passes the run's day) |
| `models/output/observations_daily.sql` + `_output.yml` | The **output port** model: one row per entity and day, dbt **model contract enforced** (column names + types), uniqueness test |
| `tests_dbt/` | A singular dbt test (staging key unique) |
| `contracts/observations_daily.odcs.yaml` | The ODCS v3.2.0 data contract of the output port (placeholders `<...>`, 3 `sql` quality rules, SLA, team, licence, expected size `size_mb` of the table, rule GP-9) |
| `tools/check_contract.py` | Contract check: (1) runs **your mesh registry's** `validate_registry.py` on the contract (ODCS schema, GP rules), (2) compares the built DuckDB table with the contract (columns, types, required), (3) runs every `sql` quality rule on it (a query that cannot run is a `FAIL` line, the next rules still run). (2) and (3) start only when (1) passes: fix its `ERROR` lines first |
| `tools/mock_from_contract.py` | **Copy** of `templates/mock_from_contract.py` of the kit (contract-first mock). The kit's `templates/` version is the source and **wins**: re-copy it when it changes |
| `dags/product_dag.py` | One Airflow 3.4 DAG: `dbt_build` (DuckDB, `run_date` = the run's day) `>>` `contract_check`. Stand-in until the platform pair's DAG factory exists |
| `tests/test_dag.py` | The DAG imports without error, has the two tasks in that order and `catchup=False` (pytest + Airflow) |
| `docs/README-TEMPLATE.md` | **Your product's README** (there is no separate report, BRIEF §9): Data product (the product sheet), Output port and data contract, Governance and ownership, How to run, Architecture and lineage, Decisions, Retrospective, Team. A complete filled example sits in a comment under each heading. Replace this README by it in your product repository |
| `docs/decisions/0000-template.md` | Template of a decision record of your pair, with a filled example: copy it to `0001-<slug>.md`, `0002-…`, `0003-…` (three per pair). Not counted by the repository checker |
| `CONTRIBUTIONS.md`, `AI_LOG.md` | Who did what, and the significant AI uses: empty tables, a filled example in a comment. `CONTRIBUTIONS.md` is a **copy** of `templates/CONTRIBUTIONS.md` of the kit (the kit wins) |
| `tools/propose_logs.py` + `.github/pull_request_template.md` | **The logs fill themselves** (`make logs`): one `CONTRIBUTIONS.md` line per merged pull request or commit of `main`, one `AI_LOG.md` line per pull request whose description fills `AI used:` (asked by the pull request template). You check, add the non-code work by hand, commit, and both sign. Standard library only, offline (`--gh` = also read the pull requests with the GitHub CLI) |
| `tests/test_propose_logs.py` | The log script on a throw-away git repository (merge commit, squash commit, direct commit, GitHub CLI data, pull request event); git + Python only |
| `profiles.yml` | dbt profile: `duckdb` target (default). The **BigQuery target is commented**: the platform pair writes it (no key in the repo, OAuth, `maximum_bytes_billed: 1000000000` = 1 GB per query) |
| `.github/workflows/ci.yml` | GitHub Actions CI on every PR: ruff + `dbt parse`, `dbt build` on DuckDB, contract check against your mesh registry, mock check; on a pull request, the log lines it will give (job summary, a warning when `AI used:` is missing) |
| `Makefile` | `make setup`, `make ci` (= lint + build + contract), `make mock`, `make logs`, `make clean` |
| `requirements.txt` / `requirements-dev.txt` | Pinned runtime (dbt-core 1.12.7, dbt-duckdb 1.11.1, duckdb 1.5.5, ruff...) / dev (Airflow 3.4.0, pytest) |

No secret, no cloud call: everything runs on a laptop with DuckDB.

**Type names.** You develop on DuckDB and publish on BigQuery, so write type names that exist on both: `string`, `bigint`,
`date`, `timestamp`. `varchar` and `double` do not exist on BigQuery (`Type not found: varchar`). A decimal number has no
common name: copy the `avg_value` line of `models/output/_output.yml` (`float64` on BigQuery, `double` on DuckDB). Avoid
`float` and `dbt.type_float()`: on DuckDB they give a 32-bit number, which loses digits.

## Route to 10 (BRIEF §10)

Do these nine things and the rubric gives you **at least 10/20** (computation: RUBRIC §3.5); then "to go to 15" and
"to go further" are in BRIEF §10.
1. The minimum of your track, live, before any bonus.
2. Every output port: a contract green in the registry CI, its SLA, two quality rules that really run, semver; answer the access requests.
3. Mesh rules green in CI by M3; your pair's delegate at every council.
4. Read at least one product of another pair of your mesh through its output port.
5. `make ci` rebuilds everything from a fresh clone; tests on keys and nulls; `maximum_bytes_billed` and the size rule kept.
6. README from `docs/README-TEMPLATE.md` filled, 3 decision records in `docs/decisions/`, `AI_LOG.md` kept.
7. A video of 8 minutes at most where your use case (or service) runs, both of you present (all three in a trio).
8. Each of you: `make logs` once a week, lines checked and linked, non-code work added, file signed.
9. Each of you, in your half of the video (your third in a trio): what your part does and why this way.

## The logs fill themselves (`make logs`)

1. In each pull request description, keep the line `AI used: none`, or write
   `AI used: <tool> | <what for> | <what we kept> | <how we checked it>` (the pull request template shows it). The CI
   prints in its job summary the two lines this pull request will give.
2. Once a week, on `main`, up to date:

```bash
make logs
```

   It adds the new lines to `CONTRIBUTIONS.md` (week of the merge, authors, link) and `AI_LOG.md`, and skips the lines
   already there. It needs only Python 3.9+ and git, so it works before `make setup` too (it then runs `python3`). The
   `Initial commit` that GitHub writes for 'Use this template' gives no line: it is the template, not your work. `make logs GH=1` also reads the pull requests with the GitHub CLI (`gh`, logged in): PR titles, author
   logins, descriptions. Without it, a merge commit gives the title, the authors of its commits and the `AI used:` lines
   of its commit messages. A git name that is not your login: one line `Alice Martin = alice-m` in `.github/logins.txt`.
3. Read the diff: right person, right words, the link works. Add by hand, with its link, what is not in this
   repository's git (contract reviews, access PRs answered and councils in the registry, incidents). Commit.
4. Before the hand-in both students (all three in a trio) sign the summary of `CONTRIBUTIONS.md` (RUBRIC §3.1: every line has evidence;
   a line you did not check is still yours once committed).

## Data size and the shared BigQuery budget (BRIEF §4.4)

BigQuery runs on the teacher's project, and the whole class shares one daily budget: a runaway query can block every
mesh for the rest of the day. So:
- pick sources of **at most 1 GB raw** (a few million rows at most) and develop on **DuckDB** on your laptop;
- BigQuery holds **only your output ports**: aggregated tables of **at most 100 MB** each, partitioned by date above
  10 MB; the contract declares the expected size of each table (`size_mb`, checked by the registry CI, rule GP-9);
- every BigQuery query of your dbt profile has **`maximum_bytes_billed: 1000000000`** (1 GB): a query that would
  read more fails at once, before it costs anything. Never remove it.

## How to run it

```bash
python3 -m venv .venv && . .venv/bin/activate
make setup                                   # pip install -r requirements.txt
git clone <URL of your mesh registry> ../mesh-registry   # or: make ci MESH_REGISTRY=<path to the kit's mesh-registry-skeleton>
make ci                                      # ruff, dbt build (DuckDB), contract check  ->  "CONTRACT OK"
make mock                                    # mock/observations_daily.csv from the contract, then --check  ->  "CHECK OK"
python -m unittest tests/test_propose_logs.py   # the log script on a throw-away git repository (git + Python only)

# Airflow DAG (optional, heavier):
pip install -r requirements-dev.txt --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-3.4.0/constraints-3.12.txt"
pytest tests/                                # the DAG imports
```

In GitHub, set the repository variable `MESH_REGISTRY_REPO` (e.g. `<org>/mesh-registry-a`) so the CI clones your mesh registry.

## What the platform pair must still build (BRIEF §3.2)

This repo is a minimal start, not the platform. Still yours to build:
- **Your mesh's template** from this one: your naming conventions, your dbt profile, your product declaration format, a real source instead of the seed.
- **The BigQuery output port**: the `bigquery` target of `profiles.yml` (the type names of the models are ready for it; dataset per pair, `maximum_bytes_billed: 1000000000` = 1 GB, EU), the publishing step, the `prod` server of the contract and the qualified table names in its quality queries.
  **Trap:** a plain `dbt build --target bigquery` builds **everything** into the target dataset: the seed and the
  staging view land in `grp_<pair>_out` next to the output port, and every reader of the pair sees them. Only the
  output port belongs there: put the seed and the staging in the pair's `grp_<pair>_work` dataset (a `+schema` per
  folder in `dbt_project.yml`; by default dbt then writes `<target dataset>_<schema>`, so a small
  `generate_schema_name` macro is needed to get exactly `grp_<pair>_work`), and check after a build that `_out` holds
  the output port alone. Not done in this template, not tested on BigQuery.
- **The audit step and the asset of the DAG**: the template DAG is two tasks on DuckDB (`dbt_build >> contract_check`),
  on purpose. Building in an audit schema, publishing only when the checks are green (write-audit-publish), and the
  Airflow asset that tells consumers a new version is out are yours to design, in the DAG factory.
- The read rights between pairs are **not** your work: the mesh registry gives them after the merge of an access pull request.
- **The shared CI**: turn `.github/workflows/ci.yml` into one **reusable workflow** `.github/workflows/product-ci.yml`
  (`on: workflow_call`) kept in **your platform repository `mesh-<x>-platform`** (for example `mesh-a-platform`), not in
  the registry (the registry holds declarations only and keeps the CI the teacher gave it); add `datacontract test` on a
  sample. Every product repository `mesh-<x>-data-product-<product>` then calls it in one job:

  ```yaml
  name: product-ci
  on: [pull_request]
  jobs:
    product:
      uses: grooptown-data-courses/mesh-a-platform/.github/workflows/product-ci.yml@main
      secrets: inherit
  ```

  Your mesh's product template, the conventions page and the onboarding guide live in `mesh-<x>-platform` too.
- **The DAG factory**: one DAG per product generated from `product.yaml` (or from the registry) on a local Airflow every pair can start; then delete `dags/product_dag.py`.
- **The conventions page** (datasets, models, DAG ids, schedule declaration) and the **onboarding guide** (from zero to a contracted output port in under 30 minutes, measured at M1).
- **Optional: your mesh's VM** (BRIEF §4.5: Ubuntu 26.04, 16 GB, 160 GB, school network or Telecom Paris VPN only,
  SSH by key, self-signed HTTPS). Host the shared things there (shared Airflow, catalog: bonus items). This template must
  keep working **without** the VM: `make ci` on DuckDB and the BigQuery output port run from a laptop and from GitHub
  Actions, never through the VM. To publish to BigQuery from the shared Airflow: target `bigquery_vm` of `profiles.yml`
  (commented) with the service account of your mesh; its key file is on the VM only (BRIEF §4.5).

## Verified (2026-12-03 to 2026-12-20, Python 3.12)

- `dbt build --target duckdb`: PASS=10 (1 seed, 1 view, 1 table, 7 tests).
- `tools/check_contract.py`: `CONTRACT OK` against the kit's `mesh-registry-skeleton` (skeleton mode) and against a Mesh A registry made with `tools/new_mesh.py --mesh A`; a contract with a wrong bound or a wrong `apiVersion` gives `CONTRACT FAILED`.
- 2026-12-19: a contract of the wrong shape (`team: a_energy`, `schema: x`, plain text, empty file, git conflict markers, bad YAML) gives a clear line and `CONTRACT FAILED`, no Python trace. Same for a `sql` quality rule with an unknown column, a syntax error, no `query:` or no number in its result.
- `make mock`: 200 rows, `CHECK OK`; `ruff`: all checks passed; `pytest tests/` with Airflow 3.4.0: 2 passed.
- 2026-12-19: the same models, seed and tests also pass on a local BigQuery **emulator** (dbt-bigquery 1.12.4, PASS=10), and the 3 quality queries of the contract run there.
- 2026-12-19: on the **real BigQuery**, from the teacher's account and in an existing test dataset: `dbt build --target bigquery` gives PASS=10, ERROR=0.
- 2026-12-20: `make ci` on a fresh copy (Python 3.12.9, ruff 0.17.8): all checks passed, PASS=10, `CONTRACT OK`;
  `tests/test_propose_logs.py` 5 / 5 on a throw-away git repository (merge commit, squash commit with co-author, direct
  commit, saved `gh pr list` JSON, pull request event), on Python 3.12.9 and on the stock macOS Python 3.9.6.
- 2026-12-21: on the **real BigQuery** (teacher's account, a test dataset deleted after): `dbt build --target bigquery --vars '{run_date: …}'` PASS=10 for 2027-01-25 (3 rows) and twice for 2027-01-27 (9 rows both times: repeatable), and the 3 `sql` quality rules of the contract run on the BigQuery table: 0, 0, 0.
- 2026-12-21: on GitHub, a repository made with 'Use this template': the CI is green (31 s, against the real mesh registry A), and after a merged pull request `make logs GH=1` writes the CONTRIBUTIONS.md and AI_LOG.md rows (it also listed the template's 'Initial commit': skipped since the change of 2026-12-21 below, not re-run on GitHub).
- 2026-12-21: `tests/test_propose_logs.py` 7 / 7 (new: a root `Initial commit` gives no line, `make logs` without a `.venv` runs `python3`), on Python 3.13 and the stock macOS Python 3.9.6; `ruff check dags tools tests` (ruff 0.17.8): all checks passed.
- Not verified: on the real BigQuery, a build from a student account.

## Changelog

- 2026-12-21: `make logs` skips the root commit `Initial commit` of a repository made with 'Use this template' (its
  author is whoever clicked the button) and runs with `python3` when there is no `.venv` yet; two tests added.
- 2026-12-20: no separate report: `docs/README-TEMPLATE.md` (the product's README, filled example) and
  `docs/decisions/0000-template.md`; `CONTRIBUTIONS.md`, `AI_LOG.md`, the pull request template with its `AI used:` field
  and `tools/propose_logs.py` (`make logs`, CI job summary) so the logs are proposed from git; the route to 10; the
  platform to-do names the audit step, the asset and the trap of a plain `dbt build --target bigquery`.
- 2026-12-19: type names that exist on DuckDB and BigQuery (`string`; `float64` / `double` for decimals) in the models, the seed, the `unique` test and the contract queries. The DuckDB tables are unchanged.
- 2026-12-19: `tools/check_contract.py`: a `sql` quality rule whose query cannot run is one `FAIL` line with the DuckDB message, and the other rules are still checked.
- 2026-12-19: `tools/check_contract.py` no longer ends in a Python trace on a contract of the wrong shape; the table checks wait until the registry CI passes.
- 2026-12-19: `product.yaml` shows a complete filled example in comments; the contract points to the filled example of the registry.
- 2026-12-03: first version.
- 2026-12-05: the contract names its exact `source` next to its `licence` (policy GP-6, share-alike for ODbL).
- 2026-12-13: data-size rule: sources ≤ 1 GB raw, output ports ≤ 100 MB with `size_mb` in the contract (policy GP-9),
  `maximum_bytes_billed` = 1 GB in the BigQuery target example.
- 2026-12-14: the optional mesh VM (one per mesh, run by the platform pair) named in the platform to-do list; the
  template stays laptop + GitHub only.
