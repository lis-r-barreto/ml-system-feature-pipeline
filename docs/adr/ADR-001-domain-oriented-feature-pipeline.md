# ADR-001: Domain-Oriented Feature Pipeline Architecture (FTI + Feast + Airflow)

- **Status:** Accepted
- **Date:** 2026-12-12
- **Reference:** *From MLOps to ML Systems with Feature/Training/Inference Pipelines* (Hopsworks)

## Context

We are building a standalone, containerized **Financial Feature Store** repository (`ml-system-feature-pipeline`) focused exclusively on the **Feature Pipeline (F)** layer for financial ML use cases (`credit`, `fraud`, `churn`), supporting both `batch` (offline) and `real_time` (low-latency online) feature stores.

According to the Hopsworks Feature/Training/Inference (FTI) architecture:
1. A Feature Pipeline is developed, tested, and operated independently from Training (T) and Inference (I) pipelines, communicating through a stateful **Feature Store**.
2. Features must be stored **unencoded** in the Feature Store so they remain reusable across models and exploratory analysis; encoding/scaling belongs in Training and Inference.
3. Data validation (schema + invariants) must occur **before** ingestion into the Feature Store, and point-in-time / causal correctness (`t - 1`) must prevent temporal leakage.
4. Framework and orchestrator choices depend on data volume and freshness: Pandas + Airflow fit batch and scheduled micro-batch ingestion, whereas continuous sub-second streaming requires a dedicated streaming engine (e.g., Flink / Spark Streaming).

## Decision

1. **Strict Feature-Only Repository Boundary (`FTI` Separation):**
   - This repository contains only the Feature Pipeline (`src/financial_feature_store/`), Feast repository (`feature_repo/`), and Airflow ingestion DAGs (`dags/feature_ingest.py`). Training, model registries (MLflow), and serving are excluded.
   - A hexagonal `FeatureStore` port (`src/financial_feature_store/ports/feature_store.py`) decouples feature computation from storage (`FeastFeatureStore` for Docker/production, `InMemoryFeatureStore` for fast offline unit tests).

2. **Domain & Store-Type Orientation (`src/financial_feature_store/domains/registry.py`):**
   - Every pipeline execution and Airflow DAG is explicitly parameterized by `(store_type, domain)`:
     - `batch` / `credit` (`@daily`, offline Parquet) — credit scoring & loan approval
     - `batch` / `fraud` (`@daily`, offline Parquet) — retrospective fraud detection
     - `batch` / `churn` (`@daily`, offline Parquet) — customer churn prediction
     - `real_time` / `fraud` (`*/5 * * * *` micro-batch, offline Parquet + SQLite online store materialization) — low-latency fraud scoring
   - A single DAG factory (`dags/feature_ingest.py`) generates one unpaused Airflow DAG per registered `(store_type, domain)` pair (`<store_type>_<domain>_feature_pipeline`).

3. **Unencoded Storage, Causal Aggregations, and Pre-Ingestion Validation:**
   - Raw batches and computed rolling card-window aggregations (`1d`, `7d`, `30d` strictly causal `t - 1`) are validated with **Pandera** (`core/validation.py`) and deterministic **SHA-256 `schema_hash`** checks (`core/contracts.py`) before writing to Feast.
   - Distribution statistics and drift detection (`standardized_mean_shift`, `total_variation_distance`) are emitted per batch.

4. **Dockerized Feast + Airflow Runtime:**
   - All Feast and Airflow execution runs in Docker (`docker/Dockerfile.feature`, `docker/Dockerfile.airflow`, `docker-compose.yml`), sharing the `feast_data` volume under `uid=50000, gid=0` so Airflow tasks and Feast containers have consistent read/write permissions.
   - `real_time` pipelines run as **scheduled 5-minute micro-batches** in Airflow (`*/5 * * * *`) rather than long-running daemons, matching Airflow's finite-task execution model.

## Consequences

- **Positive:**
  - Clean FTI boundary: zero training/serving dependencies (`--extra feature` only).
  - Domain-oriented visibility in Airflow UI (dedicated DAGs, tags, schedules, and Dataset outlets per domain and store type).
  - Reproducible local execution via Docker Compose with both offline Parquet and online SQLite Feast stores.
- **Trade-offs & Future Evolution:**
  - Airflow micro-batches (`*/5 * * * *`) provide ~5-minute feature freshness. If sub-second real-time freshness is required later, `real_time` ingestion should move to a continuous streaming service (e.g., Kafka + Flink/Spark Streaming) writing directly to Feast's online store, while keeping `batch` DAGs in Airflow.
  - Local PoC uses Feast `file` offline store and `sqlite` online store; production scale can swap the adapter to BigQuery/Snowflake/Delta + Redis without changing domain logic.
