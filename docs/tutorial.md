# Reproduction Tutorial: Financial Feature Store (Feast + Airflow in Docker)

This tutorial walks through running the domain-oriented **Financial Feature Store** pipeline end-to-end using Docker.

## Prerequisites

- Docker & Docker Compose (`docker compose version`)
- `uv` (optional, for running local `make check` unit/type/lint tests)

## 1. Clone and Checkout the Feature Branch

```bash
git clone https://github.com/lis-r-barreto/ml-system-feature-pipeline.git
cd ml-system-feature-pipeline
git checkout feature/migrate-feature-pipeline
```

## 2. Run a Containerized Feature Ingestion Batch (`Feast`)

Run the `batch / credit` pipeline (applies Feast entities/views and writes Parquet files into `feast_data`):

```bash
make feature
```

To run the `real_time / fraud` pipeline (writes offline Parquet **and** materializes features into Feast's SQLite online store `online_store.db`):

```bash
FEATURE_STORE_TYPE=real_time FEATURE_DOMAIN=fraud make feature
```

Expected JSON summary output includes:
- `"store_type": "real_time"`
- `"domain": "fraud"`
- `"online_materialized": true`
- `"rows_written"` for `customer_profiles`, `card_window_aggs`, and `credit_applications`

## 3. Start Airflow and Feast UI in Docker

Start PostgreSQL, Apache Airflow (`LocalExecutor`), and Feast UI:

```bash
docker compose --profile ui up --build -d
```

Check container health:

```bash
docker compose --profile ui ps
```

Wait until `airflow` and `airflow-postgres` report `(healthy)`.

## 4. Access the UIs

1. **Apache Airflow UI**: Open http://localhost:8080
   - Retrieve the generated `admin` password (first boot):
     ```bash
     docker compose exec -T airflow cat /opt/airflow/standalone_admin_password.txt
     ```
   - You will see four unpaused, domain-oriented DAGs:
     - `batch_credit_feature_pipeline` (`@daily`)
     - `batch_fraud_feature_pipeline` (`@daily`)
     - `batch_churn_feature_pipeline` (`@daily`)
     - `real_time_fraud_feature_pipeline` (`*/5 * * * *`)
   - Click any DAG (e.g., `real_time_fraud_feature_pipeline`) and click **Trigger DAG** to execute a run on demand.

2. **Feast UI**: Open http://localhost:8889
   - Select project **`financial_feature_store`**.
   - Inspect registered **Entities** (`customer`, `credit_card`, `loan_application`), **Feature Views** (`customer_profiles`, `card_window_aggs`, `credit_applications`), and **Data Sources**.

## 5. Verify Local Quality Gates (Optional)

```bash
make install
make check
```

## 6. Teardown

```bash
make down
```
