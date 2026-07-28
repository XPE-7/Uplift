"""Sample size and MDE calculator - no data loading, pure math, should load instantly."""

import streamlit as st

from analysis.statistical.power import power_curve, required_sample_size
from dashboard.components.charts import power_curve_chart
from dashboard.components.styles import configure_page, page_header

configure_page("uplift - power calculator")
page_header("Power Calculator", "How many users you need before an experiment can actually detect the effect you're hoping for.")

with st.sidebar:
    st.markdown("#### inputs")
    baseline = st.slider("baseline conversion rate", 0.001, 0.30, 0.05, format="%.3f")
    mde = st.slider("minimum detectable effect (relative)", 0.01, 0.50, 0.10, format="%.2f")
    power = st.select_slider("statistical power", options=[0.70, 0.80, 0.90], value=0.80)
    alpha = st.select_slider("significance level (α)", options=[0.01, 0.05, 0.10], value=0.05)

n_required = required_sample_size(baseline, mde, "relative", power, alpha)

st.metric("required sample size per group", f"{n_required:,}")
st.caption(f"baseline {baseline:.1%}, detecting a {mde:.0%} relative lift, {power:.0%} power, α={alpha:.2f}")

curve_data = power_curve(baseline, power_levels=(0.7, 0.8, 0.9), alpha=alpha)
st.plotly_chart(power_curve_chart(curve_data["mdes"], curve_data["curves"]), use_container_width=True)
