"""Single place that decides where the dashboard's data comes from.

Local dev connects straight to the dbt-built warehouse (data/processed/uplift.duckdb),
which already has every mart table. Streamlit Cloud never runs dbt and doesn't have
the multi-GB raw CSVs sitting around - only the 1M row sample parquet gets committed -
so in that case this builds the same mart tables in-memory, on the fly, off the
sample. Either way, every page downstream just queries mart_* tables and doesn't
need to know which path was taken.
"""

import logging
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WAREHOUSE_PATH = PROJECT_ROOT / "data" / "processed" / "uplift.duckdb"
SAMPLE_PATH = PROJECT_ROOT / "data" / "sample" / "events_sample.parquet"
MARKETING_PATH = PROJECT_ROOT / "data" / "raw" / "ab_test_marketing.csv"

logger = logging.getLogger(__name__)

N_EXPERIMENTS = 10


@st.cache_resource(show_spinner="connecting to warehouse...")
def get_connection() -> duckdb.DuckDBPyConnection:
    if WAREHOUSE_PATH.exists():
        logger.info("using local dbt warehouse at %s", WAREHOUSE_PATH)
        return duckdb.connect(str(WAREHOUSE_PATH), read_only=True)

    logger.info("no local warehouse found - building marts in-memory from the sample parquet")
    con = duckdb.connect()
    _build_marts_from_sample(con)
    return con


def _build_marts_from_sample(con: duckdb.DuckDBPyConnection) -> None:
    """Mirrors ingest/derive_experiments.py + the dbt staging/mart SQL, just run
    directly against the sample instead of the full dataset. Kept deliberately
    close to the dbt models so the two don't quietly drift apart.
    """
    con.execute(f"create table raw_events as select * from read_parquet('{SAMPLE_PATH.as_posix()}')")

    con.execute(
        """
        create table stg_events as
        select * from raw_events
        where price is not null and price >= 0 and session_id is not null
        """
    )

    con.execute(
        f"""
        create table raw_experiment_assignments as
        with top_categories as (
            select category_code, count(*) as n
            from stg_events
            where category_code is not null
            group by category_code
            order by n desc
            limit {N_EXPERIMENTS}
        ),
        candidates as (
            select
                replace(category_code, '.', '_') as experiment_id,
                category_code,
                user_id,
                min(event_time) as assigned_at
            from stg_events
            where category_code in (select category_code from top_categories)
            group by category_code, user_id
        )
        select
            experiment_id, category_code, user_id, assigned_at,
            case when hash(user_id || category_code) % 2 = 0 then 'control' else 'treatment' end as variant
        from candidates
        """
    )

    con.execute(
        """
        create table stg_experiments as
        select e.*, a.experiment_id, a.variant, a.assigned_at
        from stg_events e
        inner join raw_experiment_assignments a
            on e.user_id = a.user_id and e.category_code = a.category_code
        where e.event_time >= a.assigned_at
        """
    )

    con.execute(
        """
        create table mart_experiment_assignments as
        select
            experiment_id, user_id, variant, assigned_at::date as assignment_date,
            bool_or(event_type = 'purchase') as converted
        from stg_experiments
        group by experiment_id, user_id, variant, assigned_at
        """
    )

    con.execute(
        """
        create table mart_funnel_steps as
        select
            session_id, user_id,
            min(case when event_type = 'view' then event_time end) as viewed_at,
            min(case when event_type = 'cart' then event_time end) as carted_at,
            min(case when event_type = 'purchase' then event_time end) as purchased_at,
            bool_or(event_type = 'view') as viewed,
            bool_or(event_type = 'cart') as carted,
            bool_or(event_type = 'purchase') as purchased
        from stg_events
        group by session_id, user_id
        """
    )

    con.execute(
        """
        create table mart_session_metrics as
        with stg_sessions as (
            select
                session_id, user_id,
                min(event_time) as session_start, max(event_time) as session_end,
                count(*) as event_count,
                bool_or(event_type = 'cart') as added_to_cart,
                bool_or(event_type = 'purchase') as purchased
            from stg_events
            group by session_id, user_id
        )
        select
            session_id, user_id, session_start, session_end,
            date_diff('second', session_start, session_end) as duration_seconds,
            event_count as page_depth,
            case when event_count > 5 then 'desktop' else 'mobile' end as device_type,
            added_to_cart, purchased
        from stg_sessions
        """
    )

    con.execute(
        """
        create table mart_segment_conversions as
        with user_segments as (
            select distinct
                ea.experiment_id, ea.variant, ea.user_id, ea.converted, sm.device_type
            from mart_experiment_assignments ea
            inner join mart_session_metrics sm
                on ea.user_id = sm.user_id and sm.session_start >= ea.assignment_date
        )
        select
            experiment_id, variant, device_type,
            count(distinct user_id) as n_users,
            count(distinct case when converted then user_id end) as n_converted,
            round(count(distinct case when converted then user_id end)::double / nullif(count(distinct user_id), 0), 4) as conversion_rate
        from user_segments
        group by experiment_id, variant, device_type
        """
    )


@st.cache_data(show_spinner=False)
def list_experiments() -> list[str]:
    con = get_connection()
    rows = con.execute("select distinct experiment_id from mart_experiment_assignments order by 1").fetchall()
    return [r[0] for r in rows]


@st.cache_data(show_spinner=False)
def experiment_counts(experiment_id: str) -> dict:
    """control/treatment conversions and totals for one experiment - the raw
    numbers every statistical test in this app is built from.
    """
    con = get_connection()
    df = con.execute(
        """
        select variant, count(*) as total, sum(case when converted then 1 else 0 end) as conversions
        from mart_experiment_assignments
        where experiment_id = ?
        group by variant
        """,
        [experiment_id],
    ).df()
    counts = {row["variant"]: (int(row["conversions"]), int(row["total"])) for _, row in df.iterrows()}
    return {
        "control_conversions": counts.get("control", (0, 0))[0],
        "control_total": counts.get("control", (0, 0))[1],
        "treatment_conversions": counts.get("treatment", (0, 0))[0],
        "treatment_total": counts.get("treatment", (0, 0))[1],
    }


@st.cache_data(show_spinner=False)
def load_marketing_demo() -> pd.DataFrame:
    # source csv ships with spaced column names ("test group", "user id") -
    # normalizing once here so nothing downstream has to remember that
    df = pd.read_csv(MARKETING_PATH)
    return df.rename(columns=lambda c: c.strip().replace(" ", "_"))


@st.cache_data(show_spinner=False)
def marketing_demo_counts() -> dict:
    """psa (public service announcement, no ad) is the control arm, ad is treatment."""
    df = load_marketing_demo()
    control = df[df["test_group"] == "psa"]
    treatment = df[df["test_group"] == "ad"]
    return {
        "control_conversions": int(control["converted"].sum()),
        "control_total": len(control),
        "treatment_conversions": int(treatment["converted"].sum()),
        "treatment_total": len(treatment),
    }


@st.cache_data(show_spinner=False)
def time_between_steps_sample(n: int = 50_000) -> pd.DataFrame:
    """A box plot doesn't need all 23M sessions to show a stable distribution -
    sampling keeps this fast without changing what the chart looks like.
    """
    con = get_connection()
    return con.execute(f"select viewed_at, carted_at, purchased_at from mart_funnel_steps using sample {n} rows").df()


@st.cache_data(show_spinner="replaying experiment day by day...")
def daily_experiment_series(experiment_id: str, max_days: int = 30) -> pd.DataFrame:
    """Cumulative conversions per day since assignment, for both arms.

    Total stays constant at the final assigned cohort size - everyone's
    enrolled on day 0 via the hash split, only the outcome (converted or not)
    resolves over the following days. That's a fixed-cohort SPRT setup, which
    is what this data actually supports, not a growing-traffic approximation.

    Known simplification: users assigned late in November don't actually have
    a full 30-day runway before the raw dataset ends, so "hasn't converted by
    day N" for them is partly right-censoring (data cutoff), not a genuine
    non-conversion. A proper fix would restrict the cohort to users with at
    least N days of calendar follow-up at each day N - not done here, this is
    a demo replay per the brief, not a survival-analysis pipeline.
    """
    con = get_connection()
    df = con.execute(
        """
        with purchases as (
            select
                user_id, variant, assigned_at,
                min(case when event_type = 'purchase' then event_time end) as purchased_at
            from stg_experiments
            where experiment_id = ?
            group by user_id, variant, assigned_at
        ),
        totals as (
            select variant, count(*) as total from purchases group by variant
        ),
        enriched as (
            select
                variant,
                least(date_diff('day', assigned_at::date, purchased_at::date), ?) as day_number
            from purchases
            where purchased_at is not null
        ),
        daily as (
            select variant, day_number, count(*) as conversions_on_day
            from enriched
            group by variant, day_number
        )
        select d.variant, d.day_number, d.conversions_on_day, t.total
        from daily d
        join totals t on t.variant = d.variant
        """,
        [experiment_id, max_days - 1],
    ).df()

    totals = df.drop_duplicates("variant").set_index("variant")["total"].to_dict()

    out = pd.DataFrame({"day_number": range(max_days)})
    for variant in ["control", "treatment"]:
        daily_counts = (
            df[df["variant"] == variant]
            .set_index("day_number")["conversions_on_day"]
            .reindex(range(max_days), fill_value=0)
        )
        out[f"{variant}_cum_conversions"] = daily_counts.cumsum().values
        out[f"{variant}_total"] = totals.get(variant, 0)

    return out


@st.cache_data(show_spinner="running frequentist tests across experiments...")
def experiment_summary_table() -> pd.DataFrame:
    """One row per experiment with the full frequentist result - the overview
    table and a couple of other pages need this same cut, and re-running
    mann-whitney on a million-row arm on every rerun isn't free, hence the cache.
    """
    from analysis.statistical.frequentist import run_frequentist_test
    from dashboard.components.metrics import result_status

    rows = []
    for experiment_id in list_experiments():
        counts = experiment_counts(experiment_id)
        result = run_frequentist_test(**counts)
        rows.append(
            {
                "experiment": experiment_id,
                "control_n": counts["control_total"],
                "treatment_n": counts["treatment_total"],
                "control_rate": result.control_rate,
                "treatment_rate": result.treatment_rate,
                "relative_uplift": result.relative_uplift,
                "p_value": result.p_value,
                "significant": result.is_significant,
                "status": result_status(result.is_significant, result.relative_uplift),
            }
        )
    return pd.DataFrame(rows)
