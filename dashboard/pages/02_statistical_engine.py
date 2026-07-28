"""Frequentist deep dive on a single experiment - the main analysis page."""

import streamlit as st

from analysis.statistical.frequentist import detect_srm, run_frequentist_test
from dashboard.components.charts import confidence_interval_chart
from dashboard.components.styles import configure_page, page_header
from dashboard.data_access import experiment_counts, list_experiments, marketing_demo_counts

configure_page("uplift - statistical engine")
page_header("Statistical Engine", "Frequentist testing on one experiment at a time - z-test, t-test, Mann-Whitney, and SRM.")

with st.sidebar:
    st.markdown("#### data source")
    source = st.radio("dataset", ["ecommerce experiments", "marketing A/B (quick demo)"], label_visibility="collapsed")

if source == "ecommerce experiments":
    experiment = st.selectbox("experiment", list_experiments())
    counts = experiment_counts(experiment)
    experiment_label = experiment
else:
    counts = marketing_demo_counts()
    experiment_label = "marketing_ab_ad_vs_psa"

result = run_frequentist_test(**counts)
srm = detect_srm(counts["control_total"], counts["treatment_total"])

col1, col2 = st.columns(2)
col1.metric("control conversion rate", f"{result.control_rate:.2%}", help=f"{counts['control_conversions']:,} / {counts['control_total']:,}")
col2.metric("treatment conversion rate", f"{result.treatment_rate:.2%}", help=f"{counts['treatment_conversions']:,} / {counts['treatment_total']:,}")

st.plotly_chart(
    confidence_interval_chart(result.ci_lower, result.ci_upper, result.absolute_uplift),
    use_container_width=True,
)

st.markdown("### test results")
results_table = {
    "metric": [
        "absolute uplift", "relative uplift", "p-value (z-test)", "p-value (t-test)",
        "p-value (mann-whitney)", "effect size (cohen's h)", "significant at α=0.05",
    ],
    "value": [
        f"{result.absolute_uplift:+.4f}",
        f"{result.relative_uplift:+.2%}",
        f"{result.p_value:.5f}",
        f"{result.p_value_ttest:.5f}",
        f"{result.p_value_mannwhitney:.5f}",
        f"{result.effect_size_h:.4f}",
        "yes" if result.is_significant else "no",
    ],
}
st.dataframe(results_table, use_container_width=True, hide_index=True)

st.markdown("### sample ratio mismatch check")
if srm["srm_detected"]:
    st.error(
        f"SRM detected - observed split is {srm['observed_ratio']:.1%} / {1 - srm['observed_ratio']:.1%} "
        f"against an expected {srm['expected_ratio']:.0%} / {1 - srm['expected_ratio']:.0%} (p={srm['p_value']:.5f}). "
        "Something upstream of randomization is broken - don't trust this result until it's fixed."
    )
else:
    st.success(f"no SRM - observed split {srm['observed_ratio']:.1%} / {1 - srm['observed_ratio']:.1%} is within noise of the expected 50/50 (p={srm['p_value']:.5f}).")
