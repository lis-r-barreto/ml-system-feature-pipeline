"""Tier 3 tests for containerized Feast, Feature Pipeline CLI, and Airflow DAG."""

from __future__ import annotations

import importlib.util
import json
import tomllib
from datetime import timedelta
from pathlib import Path
from types import ModuleType

import pytest
import yaml

from financial_feature_store.features import pipeline as feature_pipeline_mod

_REPO_ROOT = Path(__file__).resolve().parents[2]
_FORBIDDEN_CONTAINER_TOKENS = (
    "--extra train",
    "--extra serve",
    "xgboost",
    "lightgbm",
    "onnxmltools",
    "onnxruntime",
    "tensorflow",
    "torch",
    "mlflow",
)


def _load_dag_module(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_feature_pipeline_cli_runs_backfill_and_incremental_drift_into_feast(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo_dir = tmp_path / "feast_repo"
    data_dir = tmp_path / "feast_data"

    exit_code = feature_pipeline_mod.main(
        [
            "--data-source",
            "simulator",
            "--repo-path",
            str(repo_dir),
            "--data-dir",
            str(data_dir),
            "--num-customers",
            "15",
            "--backfill-days",
            "14",
            "--incremental-batches",
            "1",
            "--simulate-drift",
        ]
    )
    assert exit_code == 0

    payload = json.loads(capsys.readouterr().out)
    assert payload["store_type"] == "batch"
    assert payload["domain"] == "credit"
    assert payload["online_materialized"] is False
    assert payload["batches_run"] == 2
    assert payload["drift_detected"] is True
    assert payload["rows_written"]["customer_profiles"] == 30
    assert (data_dir / "customer_profiles.parquet").exists()
    assert (data_dir / "card_window_aggs.parquet").exists()
    assert (data_dir / "credit_applications.parquet").exists()
    assert (data_dir / "registry.db").exists()


def test_feature_pipeline_cli_real_time_fraud_materializes_online_store(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo_dir = tmp_path / "feast_repo"
    data_dir = tmp_path / "feast_data"

    exit_code = feature_pipeline_mod.main(
        [
            "--store-type",
            "real_time",
            "--domain",
            "fraud",
            "--data-source",
            "simulator",
            "--repo-path",
            str(repo_dir),
            "--data-dir",
            str(data_dir),
            "--num-customers",
            "10",
            "--backfill-days",
            "7",
            "--incremental-batches",
            "0",
        ]
    )
    assert exit_code == 0

    payload = json.loads(capsys.readouterr().out)
    assert payload["store_type"] == "real_time"
    assert payload["domain"] == "fraud"
    assert payload["online_materialized"] is True
    assert (data_dir / "online_store.db").exists()


def test_feature_dockerfiles_and_compose_wire_feast_and_airflow_only() -> None:
    required_files = [
        _REPO_ROOT / ".dockerignore",
        _REPO_ROOT / "docker" / "Dockerfile.airflow",
        _REPO_ROOT / "docker" / "Dockerfile.feature",
        _REPO_ROOT / "docker-compose.yml",
        _REPO_ROOT / "dags" / "feature_ingest.py",
    ]
    for path in required_files:
        assert path.exists(), f"Missing required container file: {path}"

    airflow_dockerfile = (_REPO_ROOT / "docker" / "Dockerfile.airflow").read_text(encoding="utf-8")
    assert "apache/airflow:2.11.2" in airflow_dockerfile
    assert "USER root" not in airflow_dockerfile
    assert "--extra feature" in airflow_dockerfile
    for token in _FORBIDDEN_CONTAINER_TOKENS:
        assert token not in airflow_dockerfile

    feature_dockerfile = (_REPO_ROOT / "docker" / "Dockerfile.feature").read_text(encoding="utf-8")
    assert "--extra feature" in feature_dockerfile
    for token in _FORBIDDEN_CONTAINER_TOKENS:
        assert token not in feature_dockerfile

    compose = yaml.safe_load((_REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    services = set(compose["services"].keys())
    assert services == {"feature", "feast-ui", "airflow-postgres", "airflow"}
    airflow_service = compose["services"]["airflow"]
    assert "/opt/airflow/dags" in str(airflow_service["volumes"])

    pyproject = tomllib.loads((_REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    extras = pyproject["project"]["optional-dependencies"]
    assert set(extras.keys()) == {"feature", "dev"}


def test_feature_ingest_dags_are_oriented_by_store_type_and_domain() -> None:
    pytest.importorskip("airflow")
    from financial_feature_store.domains import list_domain_specs

    ingest_module = _load_dag_module(_REPO_ROOT / "dags" / "feature_ingest.py")
    for spec in list_domain_specs():
        dag_id = f"{spec.store_type}_{spec.domain}_feature_pipeline"
        dag = getattr(ingest_module, dag_id)
        assert dag.dag_id == dag_id
        assert dag.catchup is False
        assert dag.is_paused_upon_creation is False
        assert dag.schedule_interval == spec.schedule
        assert dag.max_active_runs == 1
        assert spec.store_type in dag.tags
        assert spec.domain in dag.tags
        assert {"data_source", "num_customers", "simulate_drift"}.issubset(set(dag.params.keys()))
        task = dag.get_task("ingest_features")
        assert task.retries == 2
        assert task.retry_delay == timedelta(minutes=5)
        assert task.execution_timeout is not None
        expected_uri = (
            f"file:///opt/airflow/datasets/{spec.store_type}_{spec.domain}_features_ready"
        )
        assert any(outlet.uri == expected_uri for outlet in task.outlets)
