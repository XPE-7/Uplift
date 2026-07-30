# uplift

I built this because most "A/B testing dashboard" portfolio projects stop at a t-test and a bar chart, and that's not really what running experiments at a company looks like. Uplift is the tool a product analytics team would actually build in-house instead of paying for Optimizely or Statsig once they outgrow a spreadsheet: frequentist and Bayesian analysis side by side, sequential testing so you can peek at results without lying to yourself about your false positive rate, sample ratio mismatch detection (the bug that quietly invalidates more real experiments than anyone likes to admit), segment breakdowns with a Bonferroni correction instead of an unexamined pile of p-values, and PDF reports you can actually hand to a stakeholder. It runs on 110M+ real ecommerce events, not a synthetic dataset with a suspiciously clean effect size baked in.

![Overview page](docs/screenshots/01_overview.png)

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

## What's actually in here

There's no fake data here - every number on every page comes from real anonymized ecommerce behavior (110M+ events from a live multi-category store). Since the raw data has no built-in "control vs treatment" label, we manufacture 10 experiments out of it: pick the 10 highest-traffic product categories, split the users who touched each one into two groups with a deterministic hash, and treat that as an A/B test. That gives real statistical noise and real messy behavior instead of a synthetic dataset that's suspiciously clean.

### Overview

![Overview page](docs/screenshots/01_overview.png)

The landing page. One row per experiment - sample sizes, conversion rates for each side, p-value, and a status column. Three summary tiles up top answer the questions a manager actually asks first: how many tests did we run, how many actually found something, and what was the average lift on the ones that did. Pick any row from the dropdown below and it renders as a card with a colored left edge - green means the new thing won, red means the old thing won, amber means we genuinely can't tell yet. All 10 experiments here land on "inconclusive," which is the honest, correct outcome for a random 50/50 split with no real effect injected - that's what real A/B testing mostly looks like, not the neat 95%-significant win you see in blog posts.

### Statistical Engine

![Statistical Engine page](docs/screenshots/02_statistical_engine.png)

The classic frequentist toolkit - the same math taught in an intro stats class, applied properly. Pick an experiment, get the conversion rate for both groups side by side, a confidence interval chart on the difference (crosses zero = inconclusive), and three different significance tests run in parallel as cross-checks against each other. There's also a Sample Ratio Mismatch check down here, which is the single most under-tested thing in real A/B testing - it catches the case where your 50/50 split actually came out 60/40, which usually means something upstream of the experiment (not the experiment itself) is broken. A toggle at the top lets you switch to a small, already-labeled marketing dataset instead, so you can see the same statistical code work on a completely different, simpler example instantly.

### Bayesian Lab

![Bayesian Lab page](docs/screenshots/03_bayesian_lab.png)

The other major school of thought for the same question, phrased as a direct probability instead of a p-value. Two overlapping curves show the plausible range of each group's true conversion rate; how much they overlap tells you at a glance how confident you should be. "P(treatment > control)" is exactly what it sounds like - the probability the new thing is actually better, which is a far easier number to explain to a non-technical stakeholder than "p < 0.05". "Expected loss" is the number that actually should drive the ship decision: even if the odds look bad, if the two groups are close together the downside of shipping anyway is small. A plain-English explainer underneath spells out why both numbers matter and why one without the other can be misleading.

### Sequential Testing

![Sequential Testing page](docs/screenshots/04_sequential_testing.png)

Answers a different problem entirely: what if you want to check results every day the experiment is live, without the classic mistake of stopping as soon as it looks good (which quietly inflates your false-positive rate)? This page replays 30 days of a real experiment and plots a running test statistic against two boundary lines - cross the top one and the recommendation flips to "ship it," cross the bottom one and it's "no real effect, stop." A day slider lets you scrub back and forth through the replay to see exactly when (or whether) the test would have hit a boundary.

### Funnel Analysis

![Funnel Analysis page](docs/screenshots/05_funnel_analysis.png)

Before anyone buys anything, they view a product, then maybe add it to cart, then maybe actually pay. This page shows the drop-off at each step (view → cart is brutal, as it is on every real ecommerce site - about 90% drop-off, which is normal), the same funnel split by control vs. treatment, how long people typically take between steps, and a cohort retention heatmap underneath answering a completely separate question: of the people who first showed up in a given week, how many came back in later weeks. The heatmap fades out toward the newest cohorts on purpose - they haven't had time to "come back" yet.

### Power Calculator

![Power Calculator page](docs/screenshots/06_power_calculator.png)

A planning tool, not an analysis of existing data - this is what you'd use before an experiment even starts. Set your current conversion rate and the smallest improvement worth detecting, and it tells you how many users per group you need before you can trust the result. The curve chart shows why small effects are so expensive to detect: the required sample size explodes as the effect you're chasing gets smaller, which is the real reason most A/B tests run for weeks instead of days.

### Reports

![Reports page](docs/screenshots/07_reports.png)

Turns everything above into one downloadable PDF - methodology, results table, both the frequentist and Bayesian charts, and a plain-language recommendation - so you can hand a finished document to someone who will never open the dashboard themselves. (PDF export needs a system library, WeasyPrint's GTK3 dependency, that isn't installed on every machine by default - the page fails gracefully with a clear message when it's missing rather than crashing, which you can see happens here.)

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
