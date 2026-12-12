# Financial Feature Store — Feature Pipeline

Containerized, domain-oriented **Financial Feature Store** pipeline with **Feast** (Offline Parquet & SQLite Online Store) and **Apache Airflow**.

## Documentation & Architecture

- **Architecture Decision Record:** [ADR-001: Domain-Oriented Feature Pipeline Architecture](docs/adr/ADR-001-domain-oriented-feature-pipeline.md)
- **Step-by-Step Tutorial:** [Reproduction Tutorial (Feast + Airflow in Docker)](docs/tutorial.md)

## Domain & Feature Store Matrix

Pipelines are oriented by **feature store type** (`batch` vs `real_time`) and **financial domain** (`credit`, `fraud`, `churn`), modeled after Hopsworks `batch-ai-systems` and `real-time-ai-systems` financial use cases:

| Store Type | Domain | Schedule | Online Materialization | Reference Use Case |
| :--- | :--- | :--- | :--- | :--- |
| `batch` | `credit` | `@daily` | No (offline Parquet) | `batch-ai-systems/credit_scores,loan_approval` |
| `batch` | `fraud` | `@daily` | No (offline Parquet) | `batch-ai-systems/fraud_batch` |
| `batch` | `churn` | `@daily` | No (offline Parquet) | `batch-ai-systems/churn` |
| `real_time` | `fraud` | `*/5 * * * *` (micro-batch) | Yes (SQLite online store) | `real-time-ai-systems/fraud_online` |

## Demo & Screenshots

- **Video Demo:** [docs/media/demo.mp4](docs/media/demo.mp4)

### Airflow Domain DAGs (`http://localhost:8080`)
![Airflow Domain DAGs](docs/media/airflow-dags.png)

### Airflow Real-Time Fraud Micro-Batch Run
![Airflow Real-Time Fraud Run](docs/media/airflow-dag-run.png)

### Feast Feature Store UI (`http://localhost:8889`)
![Feast Feature Views](docs/media/feast-ui.png)

## GitFlow Branching Model

- `main`: Long-lived production branch.
- `develop`: Long-lived integration branch.
- `feature/<kebab-case-description>`: Exclusive local development branches cut from `develop`.

## Docker Usage (Feast & Airflow)

```bash
# Start Airflow (PostgreSQL + Airflow standalone)
make up

# Run containerized Feast apply + feature ingestion batch (default: batch / credit)
make feature

# Run a real-time domain (e.g. real_time / fraud with online store materialization)
FEATURE_STORE_TYPE=real_time FEATURE_DOMAIN=fraud make feature

# Open Feast UI in Docker (http://localhost:8889)
make feast-ui

# Tear down containers and volumes
make down
```

## Local Quality Gates

```bash
make install
make check
```
