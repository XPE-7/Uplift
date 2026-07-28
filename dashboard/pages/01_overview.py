"""Landing page - every derived experiment at a glance, plus three summary tiles."""

import pandas as pd
import streamlit as st

from dashboard.components.metrics import render_result_card
from dashboard.components.styles import configure_page, page_header
from dashboard.data_access import experiment_summary_table

configure_page("uplift - overview")
page_header("Overview", "Every experiment derived from the ecommerce data, one row each.")

summary_df = experiment_summary_table()
n_experiments = len(summary_df)
pct_significant = (summary_df["significant"].sum() / n_experiments) if n_experiments else 0
avg_uplift_significant = summary_df.loc[summary_df["significant"], "relative_uplift"].mean()

col1, col2, col3 = st.columns(3)
col1.metric("experiments analyzed", str(n_experiments))
col2.metric("reached significance", f"{pct_significant:.0%}")
col3.metric(
    "avg uplift (significant only)",
    f"{avg_uplift_significant:+.1%}" if pd.notna(avg_uplift_significant) else "n/a",
)

st.markdown("### results")

display_df = summary_df.copy()
display_df["control_rate"] = display_df["control_rate"].map(lambda x: f"{x:.2%}")
display_df["treatment_rate"] = display_df["treatment_rate"].map(lambda x: f"{x:.2%}")
display_df["relative_uplift"] = display_df["relative_uplift"].map(lambda x: f"{x:+.1%}")
display_df["p_value"] = display_df["p_value"].map(lambda x: f"{x:.4f}")
display_df["status"] = display_df["status"].str.replace("_", " ").str.upper()

st.dataframe(
    display_df[
        ["experiment", "control_n", "treatment_n", "control_rate", "treatment_rate", "relative_uplift", "p_value", "status"]
    ],
    use_container_width=True,
    hide_index=True,
)

st.markdown("### drill into an experiment")
# streamlit doesn't support clickable table rows cleanly, a selectbox does the job
selected = st.selectbox("pick an experiment", summary_df["experiment"])
row = summary_df[summary_df["experiment"] == selected].iloc[0]

render_result_card(
    title=selected,
    subtitle=f"control {row['control_rate']:.2%} vs treatment {row['treatment_rate']:.2%}  ·  p={row['p_value']:.4f}",
    value=f"{row['relative_uplift']:+.1%}",
    status=row["status"],
)
st.caption("Statistical Engine, Bayesian Lab, and Funnel Analysis in the sidebar all go deeper on whichever experiment you pick there.")
