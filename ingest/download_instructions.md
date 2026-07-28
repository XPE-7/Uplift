# getting the raw data

Nothing in this pipeline downloads data automatically — the Kaggle API needs
an auth token and that's one more credential to manage for a personal
project, so it's just not worth it. Two manual downloads, five minutes, done.

## 1. eCommerce Behavior Data (main dataset)

https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store

Needs a free Kaggle account. Download the zip (it's a few GB), extract it,
and you'll get two CSVs: `2019-Oct.csv` and `2019-Nov.csv`.

Drop them here:

```
data/raw/2019-Oct.csv
data/raw/2019-Nov.csv
```

Only using Oct + Nov 2019 out of the full multi-year dataset — that's already
~180M rows combined, more than enough to work with locally without pulling
the entire 285M row archive.

## 2. Marketing A/B Testing (small dataset)

https://www.kaggle.com/datasets/faviovaz/marketing-ab-testing

Tiny file (~3MB), pre-labeled, powers the "quick demo" mode so the dashboard
has something to show without waiting on the big dataset to process. Rename
it on the way in:

```
data/raw/ab_test_marketing.csv
```

This one's small enough to just commit to the repo, unlike the ecommerce
CSVs which stay gitignored.

## sanity check

Once both are in place:

```
ls data/raw/
```

should show `2019-Oct.csv`, `2019-Nov.csv`, and `ab_test_marketing.csv`.
`ingest/clean_events.py` will fail loudly and tell you exactly what's
missing if you skip this step and try to run the pipeline anyway.
