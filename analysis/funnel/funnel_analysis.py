"""Funnel and drop-off math on top of mart_funnel_steps.

The actual calculations live in plain pandas functions so they can be unit
tested without spinning up DuckDB - FunnelAnalyzer is just a thin wrapper that
pulls the mart table and hands it off to them.
"""

from dataclasses import dataclass

import pandas as pd

FUNNEL_STEPS = ["viewed", "carted", "purchased"]
STEP_LABELS = {"viewed": "view", "carted": "cart", "purchased": "purchase"}


def compute_funnel(funnel_df: pd.DataFrame) -> pd.DataFrame:
    """funnel_df: one row per session with boolean viewed/carted/purchased columns
    (same shape as mart_funnel_steps). Returns one row per step with count,
    conversion_rate (against the first step) and drop_off_rate (against the
    previous step).
    """
    rows = []
    prev_count = None
    first_count = None

    for step in FUNNEL_STEPS:
        count = int(funnel_df[step].sum())
        if first_count is None:
            first_count = count

        conversion_rate = count / first_count if first_count else 0.0
        drop_off_rate = 1 - (count / prev_count) if prev_count else 0.0

        rows.append(
            {
                "step": STEP_LABELS[step],
                "count": count,
                "conversion_rate": conversion_rate,
                "drop_off_rate": drop_off_rate,
            }
        )
        prev_count = count

    return pd.DataFrame(rows)


def compute_funnel_by_variant(funnel_df: pd.DataFrame, variant_col: str = "variant") -> pd.DataFrame:
    """Same as compute_funnel but split by variant, for control vs treatment side by side."""
    parts = []
    for variant, sub in funnel_df.groupby(variant_col):
        part = compute_funnel(sub)
        part["variant"] = variant
        parts.append(part)
    return pd.concat(parts, ignore_index=True)


def median_time_between_steps(funnel_df: pd.DataFrame) -> dict:
    """funnel_df needs viewed_at/carted_at/purchased_at timestamp columns. Only
    counts sessions that actually completed both steps of a transition - can't
    measure a gap that never happened.
    """
    view_to_cart = (funnel_df["carted_at"] - funnel_df["viewed_at"]).dropna()
    cart_to_purchase = (funnel_df["purchased_at"] - funnel_df["carted_at"]).dropna()

    def median_minutes(deltas):
        if len(deltas) == 0:
            return None
        return float(deltas.dt.total_seconds().median() / 60)

    return {
        "view_to_cart_minutes": median_minutes(view_to_cart),
        "cart_to_purchase_minutes": median_minutes(cart_to_purchase),
    }


def session_completion_rates(funnel_df: pd.DataFrame) -> dict:
    """% of sessions that reached each step at all, against total session count.
    Different cut than compute_funnel's step-over-step conversion - this one
    doesn't care about order, just whether the step happened anywhere.
    """
    total_sessions = len(funnel_df)
    if total_sessions == 0:
        return {step: 0.0 for step in FUNNEL_STEPS}
    return {step: float(funnel_df[step].sum() / total_sessions) for step in FUNNEL_STEPS}


@dataclass
class FunnelAnalyzer:
    """DuckDB-facing wrapper - pulls mart_funnel_steps (and, for the variant
    comparison, mart_experiment_assignments) and hands off to the functions above.
    """

    con: object  # duckdb.DuckDBPyConnection, left untyped to avoid importing duckdb here

    def funnel_summary(self) -> pd.DataFrame:
        df = self.con.execute("select viewed, carted, purchased from mart_funnel_steps").df()
        return compute_funnel(df)

    def funnel_by_variant(self, experiment_id: str) -> pd.DataFrame:
        df = self.con.execute(
            f"""
            select f.viewed, f.carted, f.purchased, a.variant
            from mart_funnel_steps f
            inner join mart_experiment_assignments a on f.user_id = a.user_id
            where a.experiment_id = '{experiment_id}'
            """
        ).df()
        return compute_funnel_by_variant(df)

    def time_between_steps(self) -> dict:
        df = self.con.execute("select viewed_at, carted_at, purchased_at from mart_funnel_steps").df()
        return median_time_between_steps(df)

    def session_completion(self) -> dict:
        df = self.con.execute("select viewed, carted, purchased from mart_funnel_steps").df()
        return session_completion_rates(df)
