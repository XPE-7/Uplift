"""Single source of truth for where things live on disk.

Every script in ingest/ imports from here instead of hardcoding relative
paths — saves a headache when this eventually runs inside the airflow
container where the working directory isn't the repo root.
"""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
SAMPLE_DIR = PROJECT_ROOT / "data" / "sample"

EVENTS_OCT = RAW_DIR / "2019-Oct.csv"
EVENTS_NOV = RAW_DIR / "2019-Nov.csv"
MARKETING_AB = RAW_DIR / "ab_test_marketing.csv"

DUCKDB_PATH = PROCESSED_DIR / "uplift.duckdb"
