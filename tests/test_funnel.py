import pandas as pd
import pytest

from analysis.funnel.cohort_retention import build_retention_matrix
from analysis.funnel.funnel_analysis import (
    compute_funnel,
    compute_funnel_by_variant,
    median_time_between_steps,
    session_completion_rates,
)


def _funnel_df(n_view=100, n_cart=40, n_purchase=10):
    rows = [
        {"viewed": True, "carted": i < n_cart, "purchased": i < n_purchase}
        for i in range(n_view)
    ]
    return pd.DataFrame(rows)


def test_funnel_step_counts():
    result = compute_funnel(_funnel_df(100, 40, 10))
    assert result.loc[result["step"] == "view", "count"].iloc[0] == 100
    assert result.loc[result["step"] == "cart", "count"].iloc[0] == 40
    assert result.loc[result["step"] == "purchase", "count"].iloc[0] == 10


def test_funnel_conversion_rate_is_against_first_step():
    result = compute_funnel(_funnel_df(100, 40, 10))
    purchase_rate = result.loc[result["step"] == "purchase", "conversion_rate"].iloc[0]
    assert purchase_rate == pytest.approx(0.10)


def test_funnel_drop_off_rate_is_against_previous_step():
    result = compute_funnel(_funnel_df(100, 40, 10))
    cart_drop_off = result.loc[result["step"] == "cart", "drop_off_rate"].iloc[0]
    assert cart_drop_off == pytest.approx(0.60)  # lost 60% of viewers before cart


def test_funnel_by_variant_splits_correctly():
    control = _funnel_df(100, 40, 10)
    control["variant"] = "control"
    treatment = _funnel_df(100, 50, 20)
    treatment["variant"] = "treatment"
    combined = pd.concat([control, treatment], ignore_index=True)

    result = compute_funnel_by_variant(combined)
    treatment_purchases = result[(result["variant"] == "treatment") & (result["step"] == "purchase")]
    assert treatment_purchases["count"].iloc[0] == 20


def test_session_completion_rates():
    rates = session_completion_rates(_funnel_df(100, 40, 10))
    assert rates["viewed"] == pytest.approx(1.0)
    assert rates["carted"] == pytest.approx(0.40)
    assert rates["purchased"] == pytest.approx(0.10)


def test_median_time_between_steps():
    df = pd.DataFrame(
        {
            "viewed_at": pd.to_datetime(["2019-10-01 00:00:00", "2019-10-01 00:00:00"]),
            "carted_at": pd.to_datetime(["2019-10-01 00:05:00", "2019-10-01 00:10:00"]),
            "purchased_at": pd.to_datetime([None, "2019-10-01 00:20:00"]),
        }
    )
    result = median_time_between_steps(df)
    assert result["view_to_cart_minutes"] == pytest.approx(7.5)
    # only one session actually completed cart -> purchase, median is just that gap
    assert result["cart_to_purchase_minutes"] == pytest.approx(10.0)


def test_cohort_retention_matrix_shape_and_values():
    cohort_counts = pd.DataFrame(
        [
            {"cohort_week": "2019-10-01", "week_number": 0, "active_users": 100, "cohort_size": 100},
            {"cohort_week": "2019-10-01", "week_number": 1, "active_users": 30, "cohort_size": 100},
            {"cohort_week": "2019-10-08", "week_number": 0, "active_users": 80, "cohort_size": 80},
        ]
    )
    matrix = build_retention_matrix(cohort_counts)
    assert matrix.loc["2019-10-01", 0] == pytest.approx(1.0)
    assert matrix.loc["2019-10-01", 1] == pytest.approx(0.30)
