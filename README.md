# Financial Feature Store — Feature Pipeline

Containerized, domain-oriented **Financial Feature Store** pipeline with **Feast** (Offline Parquet & SQLite Online Store) and **Apache Airflow**.

## Domain & Feature Store Matrix

Pipelines are oriented by **feature store type** (`batch` vs `real_time`) and **financial domain** (`credit`, `fraud`, `aml`, `churn`), modeled after Hopsworks `batch-ai-systems` and `real-time-ai-systems` financial use cases:

| Store Type | Domain | Online Materialization | Reference Use Case |
| :--- | :--- | :--- | :--- |
| `batch` | `credit` | No (offline Parquet) | `batch-ai-systems/credit_scores,loan_approval` |
| `batch` | `fraud` | No (offline Parquet) | `batch-ai-systems/fraud_batch` |
| `batch` | `churn` | No (offline Parquet) | `batch-ai-systems/churn` |
| `real_time` | `fraud` | Yes (SQLite online store) | `real-time-ai-systems/fraud_online` |
| `real_time` | `aml` | Yes (SQLite online store) | `real-time-ai-systems/aml` |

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
