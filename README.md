# ML System Feature Pipeline

Containerized Banking Feature Engineering Pipeline with **Feast** (Offline Parquet Feature Store) and **Apache Airflow**.

## Scope

This repository is dedicated exclusively to the **Feature Pipeline (F)**:
- Canonical Feature Group contracts & Pandera validation (`src/banking_fti/core/`)
- Feature Store port & Feast Offline Parquet / In-Memory adapters (`src/banking_fti/ports/`, `src/banking_fti/adapters/`)
- Causal window aggregations, CSV loader, synthetic simulator, and drift-aware ingestion (`src/banking_fti/features/`)
- Feast repository (`feature_repo/`)
- Airflow DAG (`dags/feature_ingest.py`)
- Dockerized Feast + Airflow runtime (`docker/Dockerfile.feature`, `docker/Dockerfile.airflow`, `docker-compose.yml`)

## GitFlow Branching Model

- `main`: Long-lived production branch.
- `develop`: Long-lived integration branch.
- `feature/<kebab-case-description>`: Exclusive local development branches cut from `develop`.

## Docker Usage (Feast & Airflow)

Run the Feast + Airflow stack with Docker Compose:

```bash
# Start Airflow (PostgreSQL + Airflow standalone)
make up

# Run containerized Feast apply + feature ingestion batch
make feature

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
