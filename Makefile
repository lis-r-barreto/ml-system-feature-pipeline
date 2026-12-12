.PHONY: install lint format-check typecheck test check fetch-data up down feature airflow feast-ui clean

install:
	uv sync --extra feature --extra dev

lint:
	uv run ruff check src tests feature_repo dags

format-check:
	uv run ruff format --check src tests feature_repo dags

typecheck:
	uv run mypy src tests feature_repo

test:
	uv run pytest

check: lint format-check typecheck test

fetch-data:
	uv run python -m financial_feature_store.features.csv_loader --raw-dir data/raw

up:
	docker compose up --build -d

down:
	docker compose down -v

feature:
	docker compose --profile batch up --build feature

airflow:
	docker compose up --build airflow

feast-ui:
	docker compose --profile ui up --build feast-ui

clean:
	rm -rf .coverage .pytest_cache .mypy_cache .ruff_cache || true
	find . -type d -name __pycache__ -prune -exec rm -rf {} + || true
	find . -type d -name .ipynb_checkpoints -prune -exec rm -rf {} + || true
