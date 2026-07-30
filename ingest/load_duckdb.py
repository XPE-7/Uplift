"""Materializes the cleaned parquet into a persistent local DuckDB file.

dbt (via dbt-duckdb) points at this same .duckdb file, so this step exists
mainly so dbt has real tables to select from instead of scanning parquet on
every run. Gitignored - everyone rebuilds this locally from the parquet.
"""

import logging

import duckdb

from ingest.paths import DUCKDB_PATH, PROCESSED_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def main() -> None:
    events_glob = (PROCESSED_DIR / "events_2019_*.parquet").as_posix()
    assignments_path = (PROCESSED_DIR / "experiment_assignments.parquet").as_posix()

    con = duckdb.connect(str(DUCKDB_PATH))
    con.execute("pragma memory_limit='3GB'")
    con.execute("pragma threads=2")
    con.execute(f"create or replace table raw_events as select * from read_parquet('{events_glob}')")
    con.execute(
        f"create or replace table raw_experiment_assignments as select * from read_parquet('{assignments_path}')"
    )

    n_events = con.execute("select count(*) from raw_events").fetchone()[0]
    n_assignments = con.execute("select count(*) from raw_experiment_assignments").fetchone()[0]
    con.close()

    logger.info("loaded %d events and %d experiment assignments into %s", n_events, n_assignments, DUCKDB_PATH)


if __name__ == "__main__":
    main()
