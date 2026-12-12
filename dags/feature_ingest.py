"""Airflow DAG: domain-oriented Financial Feature Store ingestion pipeline."""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from typing import Any

from airflow import DAG
from airflow.datasets import Dataset
from airflow.models.param import Param
from airflow.operators.python import ExternalPythonOperator

DEFAULT_START = datetime(2026, 2, 1, tzinfo=UTC)
FEAST_FEATURES_DATASET_URI = "file:///opt/airflow/datasets/feast_features_ready"


def _ingest_features(params: dict[str, Any] | None = None) -> dict[str, Any]:
    import os
    from pathlib import Path

    from financial_feature_store.features.pipeline import run_stage1_ingestion

    params = params or {}
    repo_path = Path(
        os.environ.get("FEAST_REPO_PATH", "/home/airflow/financial-feature-store/feature_repo")
    )
    data_dir = Path(
        os.environ.get("FEAST_DATA_DIR", "/home/airflow/financial-feature-store/feature_repo/data")
    )
    raw_dir = Path(os.environ.get("RAW_DATA_DIR", "/home/airflow/financial-feature-store/data/raw"))

    store_type = str(params.get("store_type") or "batch")
    domain = str(params.get("domain") or "credit")
    data_source = str(params.get("data_source") or "auto")
    num_customers = int(params.get("num_customers") or 120)
    backfill_days = int(params.get("backfill_days") or 90)
    seed = int(params.get("seed") or 42)
    incremental_batches = int(params.get("incremental_batches") or 1)
    simulate_drift = bool(params.get("simulate_drift") or False)

    summary = run_stage1_ingestion(
        repo_path=repo_path,
        data_dir=data_dir,
        data_source=data_source,  # type: ignore[arg-type]
        raw_dir=raw_dir,
        num_customers=num_customers,
        backfill_days=backfill_days,
        seed=seed,
        incremental_batches=incremental_batches,
        simulate_drift=simulate_drift,
        store_type=store_type,  # type: ignore[arg-type]
        domain=domain,  # type: ignore[arg-type]
    )
    return summary.to_dict()


feature_ingest_dag = DAG(
    dag_id="feature_ingest",
    description="Domain-oriented Financial Feature Store ingestion pipeline (batch & real-time).",
    schedule=None,
    start_date=DEFAULT_START,
    catchup=False,
    max_active_runs=1,
    render_template_as_native_obj=True,
    params={
        "store_type": Param("batch", type="string", enum=["batch", "real_time"]),
        "domain": Param("credit", type="string", enum=["credit", "fraud", "aml", "churn"]),
        "data_source": Param("auto", type="string", enum=["auto", "csv", "simulator"]),
        "num_customers": Param(120, type="integer", minimum=1),
        "backfill_days": Param(90, type="integer", minimum=1),
        "seed": Param(42, type="integer"),
        "incremental_batches": Param(1, type="integer", minimum=0),
        "simulate_drift": Param(False, type="boolean"),
    },
    tags=["fp", "feast", "financial-feature-store"],
)


ingest_features_task = ExternalPythonOperator(
    task_id="ingest_features",
    python=os.environ.get(
        "FINANCIAL_FS_PYTHON", "/home/airflow/financial-feature-store/.venv/bin/python"
    ),
    python_callable=_ingest_features,
    op_kwargs={"params": "{{ params }}"},
    dag=feature_ingest_dag,
    outlets=[Dataset(uri=FEAST_FEATURES_DATASET_URI)],
    retries=2,
    retry_delay=timedelta(minutes=5),
    execution_timeout=timedelta(hours=1),
)
