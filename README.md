# uplift

A/B testing and experimentation analytics platform, built on top of DuckDB, dbt, and a Streamlit dashboard.

More detail coming as the build progresses — this is the skeleton commit, filled in properly once the pipeline and dashboard actually exist.

## Layout

- `ingest/` — pulls the raw event data into clean parquet
- `transform/uplift_dbt/` — dbt models on top of the cleaned data
- `analysis/` — the statistical engine (frequentist, Bayesian, sequential, funnels)
- `dashboard/` — the Streamlit app
- `dags/` — the Airflow pipeline
- `tests/` — pytest coverage for the analysis modules

## Status

Work in progress. See commit history for what's actually built vs. what's still scaffolding.
