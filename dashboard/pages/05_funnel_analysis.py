"""Funnel exploration - overall funnel, control vs treatment side by side,
time between steps, and weekly cohort retention underneath.

Category and date-range filters aren't wired up here on purpose:
mart_funnel_steps is session-grain (one session can touch more than one
category), so a real per-category funnel needs a different mart than what
phase 2 built. Variant comparison was the filter that actually mattered for
this project, so that's the one that's here.
"""

import streamlit as st

from analysis.funnel.cohort_retention import CohortRetentionAnalyzer
from analysis.funnel.funnel_analysis import FunnelAnalyzer
from dashboard.components.charts import (
    funnel_chart,
    funnel_comparison_chart,
    retention_heatmap,
    time_between_steps_boxplot,
)
from dashboard.components.styles import configure_page, page_header
from dashboard.data_access import get_connection, list_experiments, time_between_steps_sample

configure_page("uplift - funnel analysis")
page_header("Funnel Analysis", "View -> cart -> purchase, drop-off at each step, and weekly cohort retention.")

con = get_connection()
analyzer = FunnelAnalyzer(con)

st.plotly_chart(funnel_chart(analyzer.funnel_summary()), use_container_width=True)

st.markdown("### by experiment variant")
experiment = st.selectbox("experiment", list_experiments())
st.plotly_chart(funnel_comparison_chart(analyzer.funnel_by_variant(experiment)), use_container_width=True)

st.markdown("### time between steps")
times = analyzer.time_between_steps()
col1, col2 = st.columns(2)
col1.metric("median view -> cart", f"{times['view_to_cart_minutes']:.1f} min" if times["view_to_cart_minutes"] is not None else "n/a")
col2.metric("median cart -> purchase", f"{times['cart_to_purchase_minutes']:.1f} min" if times["cart_to_purchase_minutes"] is not None else "n/a")

sample_df = time_between_steps_sample()
view_to_cart = (sample_df["carted_at"] - sample_df["viewed_at"]).dt.total_seconds().dropna() / 60
cart_to_purchase = (sample_df["purchased_at"] - sample_df["carted_at"]).dt.total_seconds().dropna() / 60
st.plotly_chart(time_between_steps_boxplot(view_to_cart, cart_to_purchase), use_container_width=True)

st.markdown("### weekly cohort retention")
retention_analyzer = CohortRetentionAnalyzer(con)
st.plotly_chart(retention_heatmap(retention_analyzer.retention_matrix()), use_container_width=True)
