"""Bayesian A/B analysis - posterior distributions and the ship/don't-ship call."""

import streamlit as st

from analysis.statistical.bayesian import run_bayesian_test
from dashboard.components.charts import posterior_density_chart
from dashboard.components.styles import configure_page, page_header
from dashboard.data_access import experiment_counts, list_experiments

configure_page("uplift - bayesian lab")
page_header("Bayesian Lab", "Beta-binomial posterior analysis - probability of beating control, and what it costs if you're wrong.")

experiment = st.selectbox("experiment", list_experiments())
counts = experiment_counts(experiment)

loss_threshold = st.sidebar.slider("expected loss threshold (safe to ship)", 0.0001, 0.02, 0.001, format="%.4f")

result = run_bayesian_test(**counts, loss_threshold=loss_threshold)

st.plotly_chart(posterior_density_chart(result.control_posterior, result.treatment_posterior), use_container_width=True)

col1, col2, col3 = st.columns(3)
col1.metric("P(treatment > control)", f"{result.prob_treatment_better:.1%}")
col2.metric("expected loss", f"{result.expected_loss:.4%}")
col3.metric("95% credible interval", f"[{result.ci_lower:+.3%}, {result.ci_upper:+.3%}]")

if result.safe_to_ship:
    st.success(
        f"P(treatment > control) is {result.prob_treatment_better:.1%} and expected loss "
        f"({result.expected_loss:.4%}) is under your {loss_threshold:.4%} threshold - safe to ship."
    )
elif result.prob_treatment_better <= 0.5:
    st.warning(
        f"treatment is only ahead {result.prob_treatment_better:.1%} of the time - control is the "
        "likelier winner right now, regardless of how small the expected loss looks."
    )
else:
    st.warning(f"expected loss ({result.expected_loss:.4%}) is above your {loss_threshold:.4%} threshold - not safe to ship yet.")

st.markdown("### what this actually means")
st.markdown(
    """
**P(treatment > control)** is the probability, given the data seen so far, that
treatment's true conversion rate is higher than control's. It's not the same
thing as a p-value - a p-value tells you how surprising the data would be if
there were truly no effect; this tells you directly how likely it is that
treatment wins. That's the appeal of the bayesian framing: the answer to
"should I ship this" is a probability statement about the thing you actually
care about, not a statement about a hypothetical world where nothing changed.

**Expected loss** is the number that actually drives the ship decision. A 90%
chance treatment is better sounds great until you ask how much worse things
get in the 10% of the world where you're wrong. Expected loss answers that -
it's the average conversion rate you'd give up, weighted by how likely each
outcome is, if you shipped treatment and control turned out to be the real
winner. A high P(treatment > control) paired with a high expected loss
usually means the two arms are close and the downside of guessing wrong is
real - that's a "keep collecting data" result even when the probability on
its own looks convincing.
"""
)
