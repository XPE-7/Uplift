# uplift

I built this because most "A/B testing dashboard" portfolio projects stop at a t-test and a bar chart, and that's not really what running experiments at a company looks like. Uplift is the tool a product analytics team would actually build in-house instead of paying for Optimizely or Statsig once they outgrow a spreadsheet: frequentist and Bayesian analysis side by side, sequential testing so you can peek at results without lying to yourself about your false positive rate, sample ratio mismatch detection (the bug that quietly invalidates more real experiments than anyone likes to admit), segment breakdowns with a Bonferroni correction instead of an unexamined pile of p-values, and PDF reports you can actually hand to a stakeholder. It runs on 110M+ real ecommerce events, not a synthetic dataset with a suspiciously clean effect size baked in.

<!-- screenshot of the overview page goes here once this is deployed -->

## Architecture

```
Kaggle raw CSVs (data/raw/, gitignored)
        │
        ▼
  ingest/clean_events.py        dedup, type casting, null filtering
        │
        ▼
  data/processed/*.parquet
        │
        ▼
  ingest/derive_experiments.py  hash-based control/treatment assignment
  ingest/load_duckdb.py         materializes into a local .duckdb file
        │
        ▼
  transform/uplift_dbt/         staging + mart models, dbt tests
        │
        ▼
  analysis/statistical/         frequentist, bayesian, sequential, power, segmentation
  analysis/funnel/              funnel + cohort retention
  analysis/reports/             PDF generation (WeasyPrint + Jinja2)
        │
        ▼
  dashboard/                    streamlit app, 7 pages

  dags/uplift_pipeline.py       airflow DAG wiring the ingest → dbt → sample steps together
```

The deployed dashboard doesn't run this whole chain live - it reads a 1M-row sample parquet committed to the repo (`data/sample/events_sample.parquet`) and rebuilds the mart tables from it in-memory on startup, since Streamlit Cloud has no dbt runtime and no room for a 14GB raw dataset. Local dev reads the real dbt-built warehouse instead. Both paths run through the same downstream code - see `dashboard/data_access.py`.

## Stack

- **DuckDB** - the whole pipeline runs comfortably on 5-110M rows on a laptop; there's no cluster to provision and no reason to pretend this needs one. Parquet + DuckDB reading it natively is an order of magnitude faster than CSV.
- **dbt** - the staging → mart split and the ability to write real tests against experiment integrity (both arms present, no duplicate assignments) is worth the setup even at this scale. It's also just the honest way to show SQL modeling skill instead of burying it in ad hoc scripts.
- **SciPy / statsmodels** - the standard frequentist toolkit: two-proportion z-test, t-test and Mann-Whitney as cross-checks, chi-square for SRM detection.
- **PyMC** - a small Beta-Binomial conjugate model. Overkill to reach for full MCMC machinery here, but it's what a team would already have installed if they're doing any Bayesian work at all, and it means the sampling code isn't hand-rolled.
- **Streamlit** - fastest path from "python function that returns a number" to something a non-technical stakeholder can click through, with a custom CSS layer so it doesn't look like a Streamlit tutorial.
- **Plotly (graph_objects, not express)** - express is fine for a notebook; a dashboard people actually use deserves explicit figure construction so the styling is consistent everywhere.
- **Airflow** - genuinely more orchestration than this project's data volume needs. It's here to show the pipeline productionized the way a real data team runs it on a schedule, with retries and a UI showing exactly what failed - not because five sequential Python scripts couldn't otherwise get the job done.
- **WeasyPrint** - HTML/CSS to PDF, so the report template is just a Jinja2 template instead of a second UI built in a PDF library's own layout model.

No ClickHouse, no Spark, no managed warehouse. This project stays at a scale where DuckDB is the right tool, and saying so plainly is a better engineering signal than reaching for infrastructure the data doesn't need.

## Running locally

You'll need Python 3.11+ and Docker Desktop (Docker's only required for the Airflow DAG - everything else runs without it).

1. Clone the repo and create a virtual environment:
   ```
   python -m venv venv
   venv\Scripts\pip install -r requirements.txt        # windows
   ```
2. Download the raw data - see [ingest/download_instructions.md](ingest/download_instructions.md). Two Kaggle downloads, a few minutes.
3. Run the pipeline:
   ```
   python -m ingest.clean_events
   python -m ingest.derive_experiments
   python -m ingest.load_duckdb
   python -m ingest.generate_sample
   ```
4. Build the dbt models:
   ```
   copy transform\uplift_dbt\profiles.yml.example transform\uplift_dbt\profiles.yml
   cd transform\uplift_dbt
   dbt run --profiles-dir .
   dbt test --profiles-dir .
   ```
5. Run the dashboard:
   ```
   streamlit run dashboard/app.py
   ```
6. (optional) Bring up Airflow to see the pipeline as a scheduled DAG instead of five manual commands:
   ```
   docker compose up -d
   ```
   then visit `localhost:8080` (admin/admin).

Run the test suite with `pytest tests/ -v`.

## Data

- **eCommerce Behavior Data** (Kaggle, mkechinov/ecommerce-behavior-data-from-multi-category-store) - October and November 2019 files, ~110M events combined. Goes in `data/raw/2019-Oct.csv` and `data/raw/2019-Nov.csv`. Gitignored, not committed.
- **Marketing A/B Testing** (Kaggle, faviovaz/marketing-ab-testing) - small pre-labeled dataset that powers the quick-demo toggle on the Statistical Engine page. Goes in `data/raw/ab_test_marketing.csv`. Small enough to commit directly.

Full instructions with exact download steps: [ingest/download_instructions.md](ingest/download_instructions.md).

## What I'd do differently

The sequential testing page treats "hasn't converted by day N" as a fixed-cohort outcome, which is right for users assigned early in the window but is quietly wrong for anyone assigned in the last couple weeks of the dataset - they just haven't had 30 days of runway yet. A real implementation would restrict each day's cohort to users with at least that many days of calendar follow-up. I documented the simplification instead of fixing it properly, since it only affects the demo replay, not the actual statistical engine.

I'd also reconsider running Airflow in Docker on a machine with 16GB of RAM - Docker Desktop's default WSL2 memory allocation (half the host) turned out to be a real constraint once DuckDB and dbt were both working against the full dataset inside the container, and I ended up tuning memory pragmas to fit rather than just telling people to give Docker more RAM. Both are legitimate fixes; I'd only need one of them on a beefier box.

Bayesian and frequentist results are shown on separate pages rather than reconciled into one recommendation. In practice an analyst reads both and forms their own judgment, but a "here's what each framework says and here's where they agree or disagree" summary would be a more finished product.
