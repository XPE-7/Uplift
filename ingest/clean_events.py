"""Turns the raw Kaggle CSVs into parquet, dropping the junk rows along the way.

Doing this in DuckDB rather than pandas because the Oct/Nov files are ~5GB
each uncompressed and pandas.read_csv either chokes on memory or needs
chunking logic that DuckDB just handles natively via read_csv_auto.
"""

import logging

import duckdb

from ingest.paths import EVENTS_NOV, EVENTS_OCT, PROCESSED_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# the raw event_time column looks like "2019-10-01 00:00:00 UTC" but
# read_csv_auto already sniffs it out as a real TIMESTAMP, so no strptime needed
CLEAN_SQL = """
    copy (
        select
            user_id,
            user_session as session_id,
            event_time,
            event_type,
            product_id,
            category_code,
            brand,
            price
        from read_csv_auto('{source}', sample_size=-1)
        where user_id is not null
          and event_type is not null
          and price is not null
          and price >= 0
        qualify row_number() over (
            partition by user_id, user_session, product_id, event_type, event_time
            order by event_time
        ) = 1
    ) to '{destination}' (format parquet)
"""


def clean_file(source, destination) -> None:
    if not source.exists():
        raise FileNotFoundError(
            f"{source} is missing - see ingest/download_instructions.md"
        )

    logger.info("cleaning %s", source.name)
    con = duckdb.connect()
    # the airflow container runs with a lot less RAM than a bare local run -
    # capping memory and pointing at a real temp dir makes duckdb spill to
    # disk instead of getting OOM-killed partway through a multi-GB CSV. an
    # in-memory connection has nowhere to spill to unless told explicitly.
    con.execute(f"pragma temp_directory='{PROCESSED_DIR.as_posix()}/duckdb_tmp'")
    con.execute("pragma memory_limit='5GB'")
    con.execute("pragma threads=2")
    con.execute(CLEAN_SQL.format(source=source.as_posix(), destination=destination.as_posix()))
    row_count = con.execute(f"select count(*) from read_parquet('{destination.as_posix()}')").fetchone()[0]
    con.close()
    logger.info("wrote %s (%d rows)", destination.name, row_count)


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    clean_file(EVENTS_OCT, PROCESSED_DIR / "events_2019_oct.parquet")
    clean_file(EVENTS_NOV, PROCESSED_DIR / "events_2019_nov.parquet")


if __name__ == "__main__":
    main()
