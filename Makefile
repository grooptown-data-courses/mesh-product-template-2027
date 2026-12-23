# One-command entry points (BRIEF §3.2). The CI runs the same commands.
#   make setup    venv + requirements          make build    dbt build on DuckDB (seed, models, tests)
#   make lint     ruff + dbt parse              make contract registry CI + built table vs contract
#   make mock     mock output port from the contract (M1 contract first)          make ci   lint + build + contract
#   make logs     propose the new lines of CONTRIBUTIONS.md and AI_LOG.md from git (GH=1: also the pull requests, GitHub CLI)
# MESH_REGISTRY = a clone of your mesh registry (default: ../mesh-registry). PY = the venv's python.
# make logs needs only the standard library: it runs before `make setup` too (python3 when there is no .venv yet).
PY ?= .venv/bin/python
DBT ?= .venv/bin/dbt
MESH_REGISTRY ?= ../mesh-registry
export DBT_PROFILES_DIR := $(CURDIR)

.PHONY: setup lint build contract mock ci logs clean
setup:
	python3 -m venv .venv && $(PY) -m pip install -r requirements.txt
lint:
	$(PY) -m ruff check dags tools tests
	$(DBT) parse --target duckdb
build:
	$(DBT) build --target duckdb
contract:
	$(PY) tools/check_contract.py --registry "$(MESH_REGISTRY)" --duckdb product.duckdb
mock:
	$(PY) tools/mock_from_contract.py contracts/observations_daily.odcs.yaml --out mock/ && \
	$(PY) tools/mock_from_contract.py contracts/observations_daily.odcs.yaml --out mock/ --check
ci: lint build contract
logs:
	$(if $(wildcard $(PY)),$(PY),python3) tools/propose_logs.py --write $(if $(GH),--gh,)
clean:
	rm -rf target logs dbt_packages product.duckdb mock
