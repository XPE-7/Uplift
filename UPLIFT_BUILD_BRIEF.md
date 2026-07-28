# Uplift — A/B Testing & Experimentation Analytics Platform
### Claude Code Build Brief

---

## Read This First

Before writing a single line of code, read this entire document. Every section matters. The build is phased — do not skip ahead or merge phases. At the end of each phase, pause and wait for confirmation before moving to the next one.

There are two non-negotiable rules that apply to everything in this project:

**Rule 1 — Nothing should look AI-generated.** This means the code style, variable names, comments, commit messages, README, and folder structure should all feel like a real engineer built this over several weeks. No generic boilerplate. No perfect symmetry. No `# This function does X` comments that state the obvious. Write comments the way a person would — when something is non-obvious, when there's a gotcha, when you made a tradeoff. Leave a TODO or two in the code where a real engineer would have left one. Name things based on what they actually do in this domain, not generic names.

**Rule 2 — Profile separation is absolute.** This is a pure data analytics project. There is no LangGraph, no LangChain, no multi-agent orchestration, no SSE streaming, no RAG, no vector databases, no LLM calls anywhere in this codebase. Any recruiter looking at this project should see a data analyst who knows statistics, SQL, and pipeline engineering. That is all.

---

## What This Project Is

Uplift is a self-serve experimentation analytics platform. You feed it raw ecommerce event data, and it gives you a full statistical workbench — run A/B test analysis with frequentist and Bayesian methods, detect sample ratio mismatch, calculate required sample sizes, analyze conversion funnels, break results down by user segments, and generate downloadable PDF experiment reports.

The name "Uplift" is a real term in experimentation — it refers to the incremental improvement a treatment causes over the control. It is domain-appropriate.

This is the kind of tool that a product analytics team at a mid-size startup would build internally instead of paying for Optimizely or Statsig. That framing matters — it should feel practical and opinionated, not academic.

---

## Dataset Decisions

### Primary Dataset — eCommerce Behavior Data from Multi Category Store (Kaggle)

This is your main data source. It contains ~285 million user events from a real ecommerce website, with the following event types: `view`, `cart`, `remove_from_cart`, `purchase`. Each row has a `user_id`, `session_id`, `timestamp`, `event_type`, `product_id`, `category_code`, `brand`, and `price`.

Download URL: https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store

You will use October 2019 and November 2019 files (two files, combined ~9GB uncompressed). Store raw files in `data/raw/` which is gitignored. You do not need all 285M rows for local dev — sample down to ~5M rows for local DuckDB work. The Streamlit Cloud deployment runs on a 1M row sample stored as a parquet file committed to the repo under `data/sample/`.

### Secondary Dataset — Marketing A/B Testing (Kaggle)

A small, clean pre-labeled dataset with `user_id`, `test_group` (ad vs psa), `converted`, `total_ads`, `most_ads_day`, `most_ads_hour`. This is what powers the "Quick Demo" mode in the dashboard — users can see immediate statistical results without waiting for the big dataset to process.

Download URL: https://www.kaggle.com/datasets/faviovaz/marketing-ab-testing

Store in `data/raw/ab_test_marketing.csv`. This file is small (~3MB) and can be committed to the repo directly.

### What You Build from the Raw Data

From the ecommerce event data, you *derive* experiments programmatically. An experiment is defined as: pick a product category or brand, split users who interacted with it into two cohorts based on a time split or a hash-based assignment, then compare conversion rates between cohorts. This gives you a realistic multi-experiment dataset with real statistical properties rather than synthetic uniformity.

---

## Tech Stack

Be deliberate about each tool choice. When you write the README, briefly mention *why* each tool was chosen — not just that it was used.

**Local storage and querying**
- DuckDB — fast columnar analytics locally, zero server overhead, perfect for 5–10M rows. Run all SQL-based analysis and dbt transformations against DuckDB during development.
- Parquet files — store cleaned/processed data as parquet, not CSV. DuckDB reads parquet natively and it's an order of magnitude faster.

**Transformation**
- dbt (inside `transform/uplift_dbt/`) — all data modeling happens here. Staging models clean the raw events. Mart models produce experiment-ready tables. Write real dbt tests — not just `not_null` and `unique`, but custom tests like checking that every experiment has both a control and treatment group, or that event timestamps are monotonically increasing within a session.

**Statistical engine (Python)**
- SciPy — frequentist tests: two-sample t-test, chi-square test on conversion rates, Mann-Whitney U for non-normal distributions
- statsmodels — sequential testing (SPRT — Sequential Probability Ratio Test), proportions z-test, confidence interval calculation
- PyMC — Bayesian A/B analysis: model conversion rate as Beta distribution, compute posterior probability that treatment beats control, compute expected loss
- numpy — all simulation work: bootstrap confidence intervals, permutation tests, power curves

**Frontend**
- Streamlit — multi-page app with custom CSS overrides for the design system (detailed in the Design section)
- Plotly — all charts. Use `plotly.graph_objects` not `plotly.express` where you need fine-grained control. Express is fine for quick exploratory charts but the production dashboard deserves explicit figure construction.

**Orchestration**
- Airflow — one DAG for the data pipeline: download check → clean → load DuckDB → run dbt → generate sample parquet for dashboard. This is overkill for a project this size and that's the point — it demonstrates that you know how to productionize a pipeline.

**Reporting**
- WeasyPrint — PDF report generation from HTML templates. Each experiment gets a downloadable PDF with methodology, results tables, and charts rendered as base64 images.

**Infrastructure**
- Docker + Docker Compose — DuckDB runs locally, Airflow runs in Docker. Streamlit runs locally or via `streamlit run`.
- GitHub Actions — one workflow that runs dbt tests and pytest on every push to main.

**Deployment**
- Streamlit Community Cloud — free, deploys directly from GitHub. The deployed app runs on the 1M row sample parquet. Add a `streamlit_app.py` at root that imports from `dashboard/app.py`.
- No ClickHouse needed — this project stays at a scale where DuckDB is the right tool, and saying so in the README is actually a good engineering call worth documenting.

---

## Repo Structure

```
uplift/
├── data/
│   ├── raw/                    # gitignored, downloaded manually
│   ├── processed/              # gitignored, output of cleaning scripts
│   └── sample/
│       └── events_sample.parquet   # 1M rows, committed to repo
│
├── ingest/
│   ├── __init__.py
│   ├── download_instructions.md    # step by step how to get the data
│   ├── clean_events.py             # cleans raw ecommerce CSV
│   ├── derive_experiments.py       # builds experiment assignments from events
│   └── load_duckdb.py              # loads parquet into local DuckDB
│
├── transform/
│   └── uplift_dbt/
│       ├── dbt_project.yml
│       ├── profiles.yml.example
│       ├── models/
│       │   ├── staging/
│       │   │   ├── stg_events.sql
│       │   │   ├── stg_sessions.sql
│       │   │   └── stg_experiments.sql
│       │   └── marts/
│       │       ├── mart_experiment_assignments.sql
│       │       ├── mart_funnel_steps.sql
│       │       ├── mart_session_metrics.sql
│       │       └── mart_segment_conversions.sql
│       ├── tests/
│       │   ├── assert_experiment_has_both_groups.sql
│       │   └── assert_no_duplicate_assignments.sql
│       └── sources.yml
│
├── analysis/
│   ├── __init__.py
│   ├── statistical/
│   │   ├── __init__.py
│   │   ├── frequentist.py      # t-test, chi-square, z-test, SRM detection
│   │   ├── bayesian.py         # PyMC Beta-Binomial model, posterior analysis
│   │   ├── sequential.py       # SPRT sequential testing, alpha spending
│   │   ├── power.py            # MDE calculator, sample size estimator
│   │   └── segmentation.py     # segment breakdown, subgroup analysis
│   ├── funnel/
│   │   ├── __init__.py
│   │   ├── funnel_analysis.py  # step-by-step funnel with drop-off rates
│   │   └── cohort_retention.py # cohort-based retention curves
│   └── reports/
│       ├── __init__.py
│       ├── pdf_generator.py    # WeasyPrint PDF from Jinja2 HTML template
│       └── templates/
│           └── experiment_report.html
│
├── dashboard/
│   ├── app.py                  # main entrypoint, sidebar nav, global state
│   ├── pages/
│   │   ├── 01_overview.py      # experiment list, status, top-line results
│   │   ├── 02_statistical_engine.py   # frequentist deep dive
│   │   ├── 03_bayesian_lab.py         # Bayesian posteriors, expected loss
│   │   ├── 04_sequential_testing.py   # sequential test monitor
│   │   ├── 05_funnel_analysis.py      # conversion funnel explorer
│   │   ├── 06_power_calculator.py     # sample size & MDE calculator
│   │   └── 07_reports.py              # generate & download PDF reports
│   └── components/
│       ├── charts.py           # all reusable Plotly chart builders
│       ├── metrics.py          # metric card components (styled)
│       └── styles.py           # custom CSS injected via st.markdown
│
├── dags/
│   └── uplift_pipeline.py      # Airflow DAG: ingest → clean → transform → sample
│
├── tests/
│   ├── test_frequentist.py
│   ├── test_bayesian.py
│   ├── test_funnel.py
│   └── test_power.py
│
├── notebooks/
│   └── eda_ecommerce_events.ipynb   # exploratory analysis, messy is fine
│
├── .github/
│   └── workflows/
│       └── ci.yml              # dbt test + pytest on push to main
│
├── docker-compose.yml
├── Makefile
├── requirements.txt
├── .env.example
├── .gitignore
├── streamlit_app.py            # thin wrapper for Streamlit Cloud deployment
└── README.md
```

---

## Design System

The dashboard needs to look like a real internal analytics tool, not a Streamlit tutorial project. This is the most important part of the frontend — the custom CSS does most of the heavy lifting.

### Identity

The visual language should feel like a precision instrument. Think lab-grade, clinical, but with enough warmth to be usable. Statistical work is serious — the design should reflect that without being cold.

**Project name displayed as:** `uplift` (lowercase, monospace, with a small `↑` symbol before it in the sidebar)

### Color Palette

```
--bg-primary:     #0D1117    (main background, near-black)
--bg-card:        #161B27    (card and panel backgrounds)
--bg-border:      #1E2D40    (borders, dividers)
--accent-primary: #818CF8    (indigo — main interactive color, CTAs, active states)
--accent-success: #34D399    (emerald green — treatment winning, positive results)
--accent-danger:  #F87171    (soft red — control winning, negative results, SRM alert)
--accent-warning: #FBBF24    (amber — inconclusive, needs more data)
--text-primary:   #E2E8F0    (main body text)
--text-secondary: #94A3B8    (labels, captions, metadata)
--text-muted:     #475569    (placeholders, disabled states)
```

Do not use Streamlit's default blue. Override it everywhere.

### Typography

- **Headings and UI labels:** Space Grotesk (Google Fonts, load via @import in CSS) — medium weight, slightly tight letter spacing
- **Statistical values, p-values, confidence intervals, percentages:** JetBrains Mono — this is the most important typographic decision. Numbers in an analytics tool should read like code, not prose. Use this for every metric value displayed.
- **Body text and descriptions:** Inter

Load all three via Google Fonts in the injected CSS.

### Signature Design Element

The single memorable visual element: **experiment result cards use a horizontal color bar on the left edge** — green for treatment winning, red for control winning, amber for inconclusive. No badges, no colored backgrounds. Just a 3px left border that immediately communicates result status. Clean, functional, impossible to miss.

### Custom CSS Injection

In `dashboard/components/styles.py`, build a `inject_styles()` function that injects the full CSS via `st.markdown(..., unsafe_allow_html=True)`. This function gets called at the top of `app.py` before anything renders. Override:

- Streamlit's default sidebar background and text colors
- All button styles — replace default orange/red with the indigo accent
- Metric component typography — values should use JetBrains Mono
- Hide Streamlit's default top header and footer (the "Made with Streamlit" bar)
- Dataframe styling — dark background, monospace values
- Tab component styling — clean underline treatment, not the default pill style

### Page Layout Decisions

Every page follows this structure — do not deviate:
1. A short page header (title + one-sentence description of what this page does)
2. A thin horizontal divider
3. Filters/controls in the sidebar, not inline
4. Main content area split max 2 columns — resist the urge to use 3-column layouts on data pages
5. Charts before tables — visual first, raw numbers on demand

---

## Statistical Engine — What to Build

This is the core of the project. Get this right before touching the dashboard.

### Frequentist Module (`analysis/statistical/frequentist.py`)

Build a single `run_frequentist_test()` function that accepts: control conversions, control total, treatment conversions, treatment total, and alpha (default 0.05). It returns a dataclass or dict with:

- Observed conversion rates for both groups
- Absolute and relative uplift
- Two-sided p-value (use proportions z-test as primary, t-test as secondary)
- 95% confidence interval on the uplift
- Statistical significance flag
- Effect size (Cohen's h for proportions)
- Mann-Whitney U as robustness check

Also build `detect_srm()` — Sample Ratio Mismatch detection. This checks whether the observed split ratio matches the expected split ratio using a chi-square goodness-of-fit test. SRM is one of the most common real-world experiment bugs and most portfolios completely ignore it. Flag it prominently in the UI when detected.

### Bayesian Module (`analysis/statistical/bayesian.py`)

Use PyMC to model both groups as Beta-Binomial. The key outputs are:

- Posterior distribution samples for control and treatment conversion rates
- Probability that treatment beats control (P(θ_T > θ_C))
- Expected loss — what you lose in expectation if you ship the wrong variant
- Credible interval (95%) on the difference

Keep the PyMC model simple. A complex hierarchical model is not the point — clean implementation of the Beta-Binomial conjugate model is. Use `pm.Beta` priors (uninformative: alpha=1, beta=1), update with observed successes and failures. 1000 posterior samples is enough for display purposes.

The reason to include Bayesian alongside frequentist: in real product analytics teams, there is genuine debate about which framework to use. Showing both, and showing you understand the tradeoffs, is the differentiator.

### Sequential Testing Module (`analysis/statistical/sequential.py`)

Implement SPRT (Sequential Probability Ratio Test). The point of sequential testing is to let you peek at results while an experiment is running without inflating your false positive rate — this is something tools like Statsig and Eppo are built around.

Build `run_sprt()` that accepts a stream of observations (or a pre-aggregated daily result series) and returns: current test statistic, whether to stop and reject, whether to stop and accept null, or to continue collecting data. Also implement alpha spending (O'Brien-Fleming boundaries) as an alternative stopping rule.

Display this on the sequential testing page as a time-series chart showing the test statistic over time with upper and lower stopping boundaries drawn in.

### Power Calculator (`analysis/statistical/power.py`)

Build a sample size estimator. Inputs: baseline conversion rate, minimum detectable effect (as absolute or relative), desired power (default 0.8), alpha (default 0.05). Output: required sample size per group.

Also build a power curve function that sweeps MDE from 0.5% to 20% and returns required sample size at each point — this powers the interactive chart on the power calculator page.

### Segmentation (`analysis/statistical/segmentation.py`)

Given an experiment result, break it down by user segments — by device category (desktop/mobile/tablet, derived from session data), by user type (new vs returning, derived from whether they had prior sessions), and by price tier (cheap/mid/premium products). For each segment, run the full frequentist test and return a segment comparison table.

This is important: add a multiple comparisons correction (Bonferroni) when running subgroup analysis, and clearly note this in the UI. Most junior analysts ignore multiple comparisons in segmentation. Flagging it shows maturity.

---

## Funnel Analysis (`analysis/funnel/funnel_analysis.py`)

Build a `FunnelAnalyzer` class that takes the ecommerce event data and computes:

- Step-by-step conversion through the funnel: view → cart → purchase
- Drop-off rate at each step (absolute and percentage)
- Median time between steps (in minutes)
- Funnel comparison between experiment groups side by side
- Session-level funnel (what percentage of sessions complete each step)

The funnel chart should be a horizontal bar chart with step labels on the left, bar length proportional to conversion, and drop-off percentages annotated between steps. Use Plotly for this — the SVG-based chart exports cleanly to the PDF report.

Also build cohort retention in `cohort_retention.py` — take users by their first event week, track what percentage come back each subsequent week. Output as a heatmap (weeks on Y, cohort age on X, retention rate as color intensity).

---

## Airflow DAG

The DAG has five tasks in sequence:

1. `check_raw_data` — PythonOperator that checks whether the raw CSV files exist in `data/raw/`. If not, prints the download instructions and fails loudly. Do not auto-download — the Kaggle API requires authentication and that creates a paid-API-key dependency. Manual download is fine; the DAG verifies presence.
2. `clean_events` — runs `ingest/clean_events.py`. Handles the October and November files, deduplicates, drops rows with null user_id or event_type, parses timestamps, outputs two parquet files.
3. `derive_experiments` — runs `ingest/derive_experiments.py`. Builds a deterministic experiment assignment table: pick 10 category-level experiments, assign users by hash(user_id) % 2, write to `data/processed/experiment_assignments.parquet`.
4. `run_dbt` — BashOperator running `dbt run && dbt test` inside the `transform/uplift_dbt/` directory.
5. `generate_sample` — samples 1M rows stratified by event type from the processed parquet, writes to `data/sample/events_sample.parquet`.

Set schedule to `@weekly`. Use LocalExecutor, no distributed setup needed.

---

## dbt Models

### Staging layer

`stg_events.sql` — select from the raw parquet source. Cast types, rename columns to snake_case, filter out rows where `price` is null or negative, add a `date` column truncated from timestamp.

`stg_sessions.sql` — aggregate events to session level: first event time, last event time, event count, whether cart was added, whether purchase happened.

`stg_experiments.sql` — join experiment assignments onto user events. Add `variant` column (control/treatment) and `experiment_id`.

### Mart layer

`mart_experiment_assignments.sql` — one row per user per experiment. Includes assignment date, variant, and whether they converted during the experiment window. This is your primary experiment analysis table.

`mart_funnel_steps.sql` — one row per session with boolean columns for each funnel step completed and timestamps of each step.

`mart_session_metrics.sql` — session-level metrics: duration, page depth, device type (desktop if session has > 5 events, mobile otherwise — a rough but functional heuristic, document this in a dbt comment).

`mart_segment_conversions.sql` — joins experiment assignments with session metrics to produce conversion rates by segment.

Write at least 5 dbt tests total. The two custom SQL tests (experiment has both groups, no duplicate assignments) matter more than the generic schema tests — make sure they actually catch real problems.

---

## Dashboard Pages — What Each Page Does

### Page 1 — Overview (`01_overview.py`)

Landing page. Shows a summary table of all derived experiments: experiment name (the product category), sample size per group, observed conversion rates, p-value, and a status badge (Significant / Inconclusive / SRM Detected). Clicking a row (via a selectbox, not actual row clicking — Streamlit doesn't support that cleanly) navigates to a detailed view.

Also show three summary metric cards at the top: total experiments analyzed, percentage that reached significance, average observed uplift across significant experiments.

### Page 2 — Statistical Engine (`02_statistical_engine.py`)

The main frequentist analysis page. User selects an experiment from a dropdown. Page shows:

- Side-by-side conversion rate comparison (big numbers, JetBrains Mono)
- Confidence interval visualization — a horizontal plot showing the CI on the uplift with a zero reference line
- Full test results table
- SRM detection result (green checkmark or red warning)
- A toggle to switch between the ecommerce-derived experiments and the Marketing A/B dataset

### Page 3 — Bayesian Lab (`03_bayesian_lab.py`)

Bayesian analysis for the selected experiment. Show:

- Posterior distribution plot — two overlapping density curves (control in muted blue, treatment in indigo), plotted with Plotly using the samples from PyMC
- P(treatment > control) displayed as a large percentage
- Expected loss gauge — if expected loss is below a threshold (configurable, default 0.1%), show a "Safe to ship" indicator
- 95% credible interval on the difference

Add a short plain-English explanation below the chart of what the posterior probability means and what expected loss is. Write this yourself — do not copy from textbooks. It should read like something a senior analyst wrote for their team's internal wiki.

### Page 4 — Sequential Testing (`04_sequential_testing.py`)

SPRT monitoring view. For demo purposes, simulate a sequential experiment running over 30 days by replaying the ecommerce data day by day in order. Show:

- Time series chart: test statistic over time, with upper boundary (reject null, ship treatment), lower boundary (accept null, don't ship), and neutral zone
- A "day slider" that lets the user scrub through the experiment timeline
- Current recommendation: Continue / Ship Treatment / Stop Experiment

### Page 5 — Funnel Analysis (`05_funnel_analysis.py`)

Show the ecommerce funnel. User can filter by product category, date range, and experiment variant. Show:

- Overall funnel chart (view → cart → purchase) with conversion rates and drop-offs
- Side-by-side control vs treatment funnel when an experiment is selected
- Time-between-steps distribution (box plot per step transition)
- Cohort retention heatmap below the funnel

### Page 6 — Power Calculator (`06_power_calculator.py`)

Interactive tool. No data loading required — pure calculation. Sliders for:

- Baseline conversion rate (0.1% to 30%)
- Minimum detectable effect, in relative terms (1% to 50% relative lift)
- Statistical power (70%, 80%, 90%)
- Significance level (1%, 5%, 10%)

Show required sample size per group (large number, prominently displayed). Show the power curve chart — MDE on X, sample size on Y, one line per power level. This page should load instantly.

### Page 7 — Reports (`07_reports.py`)

User selects an experiment. Click "Generate Report" — this runs the full analysis pipeline for that experiment (frequentist, Bayesian, funnel breakdown) and produces a PDF via WeasyPrint. The PDF should include: experiment summary, methodology section, results table, the CI chart and posterior chart as base64-embedded PNGs, and a recommendation section.

Download button appears after generation. Keep the PDF design clean and minimal — not styled like the dashboard. White background, readable sans-serif, professional but not flashy.

---

## GitHub Instructions

This is important. The commit history is part of the portfolio.

**Repository name:** `uplift` — lowercase, no dashes, no boilerplate suffix

**Do not** create a single giant commit with everything. Build the commit history as if you actually built this over time:

- First commit: just the README skeleton and folder structure. Message: `init: project structure and brief`
- Ingest phase commits: `add raw event cleaning script`, `derive experiment assignments from user hashes`, `add duckdb loader`
- dbt commits: `add staging models for events and sessions`, `add mart layer for experiment analysis`, `add custom dbt tests for experiment integrity`
- Analysis commits: one commit per module — `frequentist engine with SRM detection`, `bayesian ab model using pymc beta-binomial`, `sequential testing sprt implementation`, `power calculator and mde curves`
- Dashboard commits: `dashboard skeleton and design system`, `add overview and statistical engine pages`, `bayesian lab and sequential testing pages`, `funnel analysis with cohort heatmap`, `power calculator page`, `reports with pdf export`
- Final commits: `add airflow dag`, `add github actions ci`, `streamlit community cloud deployment config`, `update readme with architecture diagram`

**Commit messages** should be lowercase, no period at the end, written like a real developer wrote them — short imperative phrases. Not `Added the frequentist statistical testing module with comprehensive SRM detection`. Just `frequentist engine with SRM detection`.

**Branches:** Do the work on a branch called `dev`, merge to `main` at the end of each phase via a PR. Even if you're the only person on the project, PR history tells a story.

**README structure:**
- One-paragraph description of what the project is and why you built it — written in first person, plain English, no buzzwords
- Screenshot of the dashboard (add a placeholder comment during build, fill in after deployment)
- Architecture section: a simple ASCII diagram of the data flow (raw CSV → clean.py → parquet → DuckDB → dbt → analysis modules → Streamlit)
- Stack section: list tools with a one-phrase rationale for each (not bullet points of names — explain why DuckDB instead of Postgres, why PyMC instead of scipy alone, etc.)
- Running locally section: numbered steps, assume the reader has Python and Docker, nothing else
- Data section: where to download the datasets and where to put them
- What I'd do differently: two or three honest sentences about tradeoffs made

Write the README like a person, not a product page. Avoid words like "robust", "seamless", "powerful", "comprehensive", "cutting-edge". Say what the thing actually does.

---

## Manual Setup Checklist (Read Before Starting Phase 1)

Claude Code should present this checklist to the user and wait for confirmation that each item is complete before proceeding:

- [ ] Python 3.11+ installed
- [ ] Docker Desktop running
- [ ] DuckDB CLI installed (`pip install duckdb`)
- [ ] dbt-core and dbt-duckdb installed (`pip install dbt-core dbt-duckdb`)
- [ ] Downloaded October 2019 ecommerce CSV from Kaggle and placed at `data/raw/2019-Oct.csv`
- [ ] Downloaded November 2019 ecommerce CSV from Kaggle and placed at `data/raw/2019-Nov.csv`
- [ ] Downloaded Marketing A/B Testing CSV from Kaggle and placed at `data/raw/ab_test_marketing.csv`
- [ ] Created a `.env` file by copying `.env.example`

Only start building after the user confirms all boxes are checked.

---

## Phase Plan

### Phase 1 — Foundation
Set up repo structure, `.gitignore`, `requirements.txt`, `docker-compose.yml`, `Makefile`, `.env.example`. Write `ingest/download_instructions.md`. Write the `ingest/clean_events.py` script that reads the two raw CSVs, cleans them (dedup, type casting, null filtering), and writes parquet. Write `ingest/derive_experiments.py` that produces deterministic experiment assignments. Write `ingest/load_duckdb.py`. Create the `data/sample/` directory and write a script to generate the 1M row sample parquet.

Pause and confirm with user before Phase 2.

### Phase 2 — dbt Transformations
Initialize the dbt project inside `transform/uplift_dbt/`. Write all four staging models and all four mart models. Write the five dbt tests. Run `dbt run && dbt test` and make sure all tests pass before continuing.

Pause and confirm with user before Phase 3.

### Phase 3 — Statistical Engine
Build all four modules in `analysis/statistical/`: frequentist, bayesian, sequential, power. Write pytest tests for each module in `tests/`. The tests should cover known statistical scenarios — for example, a large sample with a 20% relative lift should always come back significant, and a 50/50 split with identical conversion rates should not.

Pause and confirm with user before Phase 4.

### Phase 4 — Funnel Analysis
Build `analysis/funnel/funnel_analysis.py` and `analysis/funnel/cohort_retention.py`. These depend on the mart tables from Phase 2. Write at least basic tests for the funnel calculation.

Pause and confirm with user before Phase 5.

### Phase 5 — Dashboard
Build the full Streamlit dashboard. Start with `dashboard/components/styles.py` — get the design system right before building any pages. Then build pages in order: overview → statistical engine → bayesian lab → sequential → funnel → power calculator → reports.

The dashboard should run with `streamlit run dashboard/app.py` from the project root. Make sure navigation between pages is smooth and the sidebar always shows which page is active.

Pause and confirm with user before Phase 6.

### Phase 6 — Airflow + CI
Write the Airflow DAG in `dags/uplift_pipeline.py`. Write the GitHub Actions workflow in `.github/workflows/ci.yml` — it should install dependencies, run `dbt test`, and run `pytest tests/`. This should pass clean on a fresh checkout.

Pause and confirm with user before Phase 7.

### Phase 7 — Deployment & Polish
Write `streamlit_app.py` at the root (just imports and runs the main app, pointing at the sample parquet). Add Streamlit Cloud config (`streamlit/config.toml`) setting the dark theme. Write the full README. Do a final pass on commit history to make sure messages are clean. Create the `dev → main` PR for this final phase.

---

## Resume Bullets (Add After Build)

```
Uplift — A/B Testing & Experimentation Analytics Platform
Built a self-serve experimentation platform on 285M ecommerce events in DuckDB
with frequentist, Bayesian (PyMC Beta-Binomial), and sequential (SPRT) statistical
engines, SRM detection, multi-segment subgroup analysis with Bonferroni correction,
and WeasyPrint PDF reporting — served via Streamlit with a custom dark design system.
Transformation layer uses dbt with custom integrity tests on experiment assignments.
```

---

## Things to Avoid

- Do not add a LangGraph or LangChain layer "for fun" or "to add value." It violates the profile separation rule and will get flagged.
- Do not use `st.experimental_rerun()` or deprecated Streamlit APIs.
- Do not auto-download data in any script. The data download is always a manual step documented in `download_instructions.md`.
- Do not write docstrings for every single function. Write them where the logic is non-obvious. Over-documented code is a tell.
- Do not use `print()` for logging in production scripts. Use Python's `logging` module with proper log levels.
- Do not make the Streamlit layout too wide with too many columns. Three-column layouts on a 13-inch laptop look cluttered.
- Do not commit the `.duckdb` database file. Add it to `.gitignore`.
- Do not hard-code file paths. Use `pathlib.Path` relative to a `PROJECT_ROOT` variable defined once.

---

*End of brief. If anything here is ambiguous, make the simpler choice and add a comment explaining the tradeoff. Do not ask for clarification on things that have been specified — just build.*
