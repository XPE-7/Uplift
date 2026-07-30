"""Builds a minimal duckdb warehouse straight from the committed sample data,
so dbt has something to run against on a fresh checkout - CI doesn't have the
multi-GB raw CSVs (they're gitignored), only the 1M-row sample parquet and
the small marketing csv.

Not used in normal local dev - there you run the real pipeline
(clean_events -> derive_experiments -> load_duckdb) against the full raw
files. This is a fresh-clone/CI-only shortcut so `dbt test` has real
raw_events / raw_experiment_assignments tables to select from.
"""

import logging

import duckdb

from ingest.paths import DUCKDB_PATH, PROCESSED_DIR, PROJECT_ROOT

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

SAMPLE_PATH = PROJECT_ROOT / "data" / "sample" / "events_sample.parquet"
N_EXPERIMENTS = 10


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DUCKDB_PATH))

    con.execute(f"create or replace table raw_events as select * from read_parquet('{SAMPLE_PATH.as_posix()}')")

    con.execute(
        f"""
        create or replace table raw_experiment_assignments as
        with clean as (
            select * from raw_events
            where price is not null and price >= 0 and session_id is not null
        ),
        top_categories as (
            select category_code, count(*) as n
            from clean
            where category_code is not null
            group by category_code
            order by n desc
            limit {N_EXPERIMENTS}
        ),
        candidates as (
            select
                replace(category_code, '.', '_') as experiment_id,
                category_code, user_id,
                min(event_time) as assigned_at
            from clean
            where category_code in (select category_code from top_categories)
            group by category_code, user_id
        )
        select
            experiment_id, category_code, user_id, assigned_at,
            case when hash(user_id || category_code) % 2 = 0 then 'control' else 'treatment' end as variant
        from candidates
        """
    )

    n_events = con.execute("select count(*) from raw_events").fetchone()[0]
    n_assignments = con.execute("select count(*) from raw_experiment_assignments").fetchone()[0]
    con.close()

    logger.info("built CI warehouse: %d events, %d experiment assignments", n_events, n_assignments)


if __name__ == "__main__":
    main()
