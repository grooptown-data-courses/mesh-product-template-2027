"""One DAG for THIS data product (Airflow 3.4, `airflow.sdk` syntax as in the 22/01 Airflow block).

    dbt build (DuckDB, data known on the run's day)  >>  contract check (registry CI + built table vs contract)

The id, schedule and start date come from product.yaml. This file is a stand-in: your mesh's platform pair builds the
DAG FACTORY (BRIEF §3.2) that generates one DAG per product from product.yaml; when it exists, delete this file.
Paths (environment variables of the Airflow worker, defaults for a local Airflow started from this repository):
    PRODUCT_DIR    this repository (default: the parent folder of dags/)
    MESH_REGISTRY  a clone of your mesh registry (default: ../mesh-registry next to this repository)
    PYTHON, DBT    the Python and the dbt command of the venv with requirements.txt (default: python3, dbt)
"""
import os
from pathlib import Path

import pendulum
import yaml
from airflow.sdk import dag, task

PRODUCT_DIR = Path(os.environ.get("PRODUCT_DIR", Path(__file__).resolve().parents[1]))
PRODUCT = yaml.safe_load((PRODUCT_DIR / "product.yaml").read_text(encoding="utf-8"))   # small file: OK at parse time
REGISTRY = os.environ.get("MESH_REGISTRY", str(PRODUCT_DIR.parent / "mesh-registry"))
PYTHON = os.environ.get("PYTHON", "python3")
DBT = os.environ.get("DBT", "dbt")
ENV = {"DBT_PROFILES_DIR": str(PRODUCT_DIR), "PATH": os.environ.get("PATH", "")}


@dag(
    dag_id=f"{PRODUCT['owner']}__{PRODUCT['product']}",           # e.g. a_yourdomain__observations_daily
    schedule=PRODUCT.get("schedule", "@daily"),
    start_date=pendulum.parse(str(PRODUCT.get("start_date", "2027-01-25")), tz="UTC"),
    catchup=False,                                                 # backfill on purpose: airflow backfill create ...
    max_active_runs=1,                                             # two runs would write the same DuckDB file
    tags=["data-product", PRODUCT["owner"]],
)
def data_product():
    @task.bash(cwd=str(PRODUCT_DIR), env=ENV)
    def dbt_build(ds=None) -> str:
        # ds = the run's logical date (YYYY-MM-DD): the same day always gives the same rows (idempotent backfill)
        return f"{DBT} build --target duckdb --vars '{{run_date: {ds}}}'"

    @task.bash(cwd=str(PRODUCT_DIR), env=ENV)
    def contract_check() -> str:
        return f"{PYTHON} tools/check_contract.py --registry '{REGISTRY}' --duckdb product.duckdb"

    dbt_build() >> contract_check()


data_product()
