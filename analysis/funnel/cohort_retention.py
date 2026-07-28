"""Weekly cohort retention - group users by the week of their first event, then
track what fraction of each cohort shows up again in subsequent weeks. Classic
retention heatmap shape: cohort week on one axis, weeks-since-first-visit on
the other, retention rate as the cell value.

The user/week aggregation happens in SQL on purpose - stg_events is 100M+ rows
and there's no reason to pull that into pandas when DuckDB can group it down to
a couple dozen rows first. build_retention_matrix only ever sees that small
aggregated result, which is also what makes it easy to unit test.
"""

from dataclasses import dataclass

import pandas as pd

COHORT_SQL = """
    with weekly_activity as (
        select
            user_id,
            date_trunc('week', event_time) as event_week
        from stg_events
        group by user_id, date_trunc('week', event_time)
    ),
    first_week as (
        select user_id, min(event_week) as cohort_week
        from weekly_activity
        group by user_id
    ),
    joined as (
        select
            w.user_id,
            f.cohort_week,
            date_diff('week', f.cohort_week, w.event_week) as week_number
        from weekly_activity w
        inner join first_week f on w.user_id = f.user_id
    ),
    cohort_sizes as (
        select cohort_week, count(distinct user_id) as cohort_size
        from joined
        where week_number = 0
        group by cohort_week
    )
    select
        j.cohort_week,
        j.week_number,
        count(distinct j.user_id) as active_users,
        cs.cohort_size
    from joined j
    inner join cohort_sizes cs on j.cohort_week = cs.cohort_week
    group by j.cohort_week, j.week_number, cs.cohort_size
    order by j.cohort_week, j.week_number
"""


def build_retention_matrix(cohort_counts: pd.DataFrame) -> pd.DataFrame:
    """cohort_counts: aggregated rows with cohort_week, week_number, active_users,
    cohort_size already computed - just does the retention math and reshapes
    into a heatmap-ready matrix (cohort_week as rows, week_number as columns).
    """
    df = cohort_counts.copy()
    df["retention_rate"] = df["active_users"] / df["cohort_size"]
    return df.pivot(index="cohort_week", columns="week_number", values="retention_rate")


@dataclass
class CohortRetentionAnalyzer:
    con: object  # duckdb.DuckDBPyConnection

    def retention_matrix(self) -> pd.DataFrame:
        cohort_counts = self.con.execute(COHORT_SQL).df()
        return build_retention_matrix(cohort_counts)
