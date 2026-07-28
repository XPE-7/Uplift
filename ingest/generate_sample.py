"""Samples the cleaned events down to ~1M rows for the Streamlit Cloud deploy.

Sampled proportionally per event_type rather than uniformly at random -
purchases are a small fraction of raw events, and a uniform sample would
starve the dashboard of conversion examples. Bernoulli sampling per stratum
keeps that mix intact.
"""

import logging

import duckdb

from ingest.paths import PROCESSED_DIR, SAMPLE_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

TARGET_ROWS = 1_000_000


def main() -> None:
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    events_glob = (PROCESSED_DIR / "events_2019_*.parquet").as_posix()

    con = duckdb.connect()
    counts = con.execute(
        f"select event_type, count(*) as n from read_parquet('{events_glob}') group by event_type"
    ).fetchall()
    total = sum(n for _, n in counts)

    parts = []
    for event_type, n in counts:
        frac = min(1.0, (TARGET_ROWS * (n / total)) / n)
        parts.append(
            f"""
            select * from read_parquet('{events_glob}')
            where event_type = '{event_type}'
            using sample {frac * 100:.4f}% (bernoulli)
            """
        )

    sample_sql = " union all ".join(parts)
    destination = SAMPLE_DIR / "events_sample.parquet"
    con.execute(f"copy ({sample_sql}) to '{destination.as_posix()}' (format parquet)")

    actual_rows = con.execute(f"select count(*) from read_parquet('{destination.as_posix()}')").fetchone()[0]
    con.close()

    # TODO: revisit if the deployed dashboard ever needs more than a single
    # month's worth of seasonality - right now Oct+Nov both feed the sample
    logger.info("wrote %d rows to %s", actual_rows, destination)


if __name__ == "__main__":
    main()
