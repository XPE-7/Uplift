"""Builds a synthetic-but-realistic experiment assignment table out of the raw events.

There's no actual A/B test metadata in the Kaggle dataset - it's just
behavioral logs. So we manufacture experiments the way you'd actually reason
about them: pick the categories with enough traffic to matter, split users
into control/treatment with a deterministic hash so re-running this doesn't
reshuffle anyone, and let dbt figure out conversion later.

hash(user_id || category_code) means the same user can land in different
arms of different experiments - that's intentional, it's what would happen
with a real per-experiment randomization unit.
"""

import logging

import duckdb

from ingest.paths import PROCESSED_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

N_EXPERIMENTS = 10

TOP_CATEGORIES_SQL = """
    select category_code, count(*) as n_events
    from read_parquet('{events_glob}')
    where category_code is not null
    group by category_code
    order by n_events desc
    limit {n}
"""

ASSIGNMENTS_SQL = """
    with candidates as (
        select
            replace(category_code, '.', '_') as experiment_id,
            category_code,
            user_id,
            min(event_time) as assigned_at
        from read_parquet('{events_glob}')
        where category_code in ({category_list})
        group by category_code, user_id
    )
    select
        experiment_id,
        category_code,
        user_id,
        assigned_at,
        case when hash(user_id || category_code) % 2 = 0 then 'control' else 'treatment' end as variant
    from candidates
"""


def main() -> None:
    events_glob = (PROCESSED_DIR / "events_2019_*.parquet").as_posix()
    con = duckdb.connect()

    top_categories = con.execute(
        TOP_CATEGORIES_SQL.format(events_glob=events_glob, n=N_EXPERIMENTS)
    ).fetchall()

    if len(top_categories) < N_EXPERIMENTS:
        logger.warning(
            "only found %d categories with traffic, expected %d - run clean_events.py first if this looks wrong",
            len(top_categories),
            N_EXPERIMENTS,
        )

    category_list = ", ".join(f"'{row[0]}'" for row in top_categories)
    destination = PROCESSED_DIR / "experiment_assignments.parquet"

    sql = ASSIGNMENTS_SQL.format(events_glob=events_glob, category_list=category_list)
    con.execute(f"copy ({sql}) to '{destination.as_posix()}' (format parquet)")

    n_assignments = con.execute(f"select count(*) from read_parquet('{destination.as_posix()}')").fetchone()[0]
    con.close()

    logger.info("derived %d experiments, %d total assignments", len(top_categories), n_assignments)
    for category, n_events in top_categories:
        logger.info("  %s (%d events)", category, n_events)


if __name__ == "__main__":
    main()
