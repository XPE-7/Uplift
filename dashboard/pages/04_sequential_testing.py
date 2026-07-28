"""SPRT sequential monitoring - replays each experiment day by day and shows
when the test would have crossed a stopping boundary.
"""

import streamlit as st

from analysis.statistical.sequential import run_sprt_series
from dashboard.components.charts import sequential_monitoring_chart
from dashboard.components.styles import configure_page, page_header
from dashboard.data_access import daily_experiment_series, experiment_counts, list_experiments

configure_page("uplift - sequential testing")
page_header("Sequential Testing", "SPRT monitoring - check results daily without inflating your false positive rate.")

experiment = st.selectbox("experiment", list_experiments())
counts = experiment_counts(experiment)
baseline_rate = counts["control_conversions"] / counts["control_total"] if counts["control_total"] else 0.0

mde = st.sidebar.slider("MDE to test for (relative)", 0.02, 0.30, 0.10, format="%.2f")
p0 = baseline_rate
p1 = baseline_rate * (1 + mde)

daily = daily_experiment_series(experiment)
treatment_daily = list(zip(daily["treatment_cum_conversions"], daily["treatment_total"]))
results = run_sprt_series(treatment_daily, p0=p0, p1=p1)

max_day = len(results) - 1
day = st.slider("day", 0, max_day, max_day)

llrs = [r.log_likelihood_ratio for r in results]
upper_bound = results[0].upper_bound
lower_bound = results[0].lower_bound

st.plotly_chart(
    sequential_monitoring_chart(list(daily["day_number"]), llrs, upper_bound, lower_bound, current_day=day),
    use_container_width=True,
)

current = results[day]
recommendation = {
    "reject_null": "Ship treatment",
    "accept_null": "Stop experiment - no effect",
    "continue": "Continue collecting data",
}[current.decision]

st.metric(f"recommendation as of day {day}", recommendation)
st.caption(
    f"log-likelihood ratio: {current.log_likelihood_ratio:.2f} "
    f"(boundaries: {lower_bound:.2f} to {upper_bound:.2f})  ·  testing p0={p0:.2%} vs p1={p1:.2%}"
)
