"""Result cards and summary metric tiles.

The status is always spelled out in words on the card itself (not just the
border color) - color-blind readers shouldn't have to guess which arm won
from a red/green border alone, and the brief's "no badges" rule doesn't
preclude a plain text label.
"""

import streamlit as st

STATUS_LABELS = {
    "win": "TREATMENT WINNING",
    "loss": "CONTROL WINNING",
    "inconclusive": "INCONCLUSIVE",
}


def result_status(is_significant: bool, uplift: float) -> str:
    if not is_significant:
        return "inconclusive"
    return "win" if uplift > 0 else "loss"


def render_result_card(title: str, subtitle: str, value: str, status: str) -> None:
    label = STATUS_LABELS.get(status, status.upper())
    st.markdown(
        f"""
        <div class="result-card {status}">
            <div class="result-status">{label}</div>
            <div class="result-title">{title}</div>
            <div class="result-subtitle">{subtitle}</div>
            <div class="result-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_summary_row(metrics: list[tuple[str, str]]) -> None:
    """metrics: (label, value) pairs, rendered as st.metric tiles across a row."""
    cols = st.columns(len(metrics))
    for col, (label, value) in zip(cols, metrics):
        col.metric(label, value)
