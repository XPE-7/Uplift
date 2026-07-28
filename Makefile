.PHONY: setup clean-events derive-experiments load-db sample dbt-run dbt-test dashboard test airflow-up airflow-down

setup:
	python -m venv venv
	venv/Scripts/pip install -r requirements.txt

clean-events:
	python -m ingest.clean_events

derive-experiments:
	python -m ingest.derive_experiments

load-db:
	python -m ingest.load_duckdb

sample:
	python -m ingest.generate_sample

dbt-run:
	cd transform/uplift_dbt && dbt run

dbt-test:
	cd transform/uplift_dbt && dbt test

dashboard:
	streamlit run dashboard/app.py

test:
	pytest tests/ -v

airflow-up:
	docker compose up -d

airflow-down:
	docker compose down
