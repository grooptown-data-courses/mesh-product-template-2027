"""The DAG of this product imports like the Airflow DAG processor parses it (same approach as the Airflow deck's
tests/test_dags.py).  Run:  pytest tests/  (needs apache-airflow: requirements-dev.txt)."""
from pathlib import Path

import pytest

DagBag = pytest.importorskip("airflow.dag_processing.dagbag").DagBag
DAGS = Path(__file__).resolve().parents[1] / "dags"


@pytest.fixture(scope="session")
def dagbag():
    return DagBag(dag_folder=str(DAGS))   # Airflow 3: no include_examples argument


def test_no_import_errors(dagbag):
    assert dagbag.import_errors == {}


def test_one_dag_build_then_contract(dagbag):
    assert len(dagbag.dags) == 1                     # 1 data product = 1 DAG
    dag = next(iter(dagbag.dags.values()))
    assert dag.get_task("contract_check").upstream_task_ids == {"dbt_build"}
    assert dag.catchup is False
