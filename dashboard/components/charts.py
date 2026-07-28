"""All Plotly chart builders live here - one place to keep the dark theme and
color choices consistent instead of re-styling figures in every page.

Built with graph_objects rather than plotly.express throughout, per the
brief - express is fine for a quick exploratory plot but this is meant to
read like a production dashboard, and express hides too much of the figure
construction to get the styling exactly right.

Control/treatment always use the same two colors (cyan / indigo) so a reader
learns the mapping once and it holds across every page.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy import stats as scipy_stats

from dashboard.components.styles import COLORS

FONT_FAMILY = "Inter, sans-serif"
MONO_FAMILY = "JetBrains Mono, monospace"


def _base_layout(title: str, height: int = 380) -> dict:
    return dict(
        title=dict(text=title, font=dict(family="Space Grotesk, sans-serif", size=16, color=COLORS["text_primary"])),
        paper_bgcolor=COLORS["bg_card"],
        plot_bgcolor=COLORS["bg_card"],
        font=dict(family=FONT_FAMILY, color=COLORS["text_secondary"], size=12),
        height=height,
        margin=dict(l=60, r=30, t=50, b=40),
        hovermode="closest",
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
            font=dict(color=COLORS["text_secondary"]),
        ),
    )


def _grid_axis() -> dict:
    return dict(gridcolor=COLORS["bg_border"], zerolinecolor=COLORS["bg_border"], linecolor=COLORS["bg_border"])


def confidence_interval_chart(ci_lower: float, ci_upper: float, point_estimate: float, label: str = "Uplift") -> go.Figure:
    """Horizontal CI bar on the absolute uplift, with a zero reference line -
    if the interval crosses zero, the result is inconclusive at a glance.
    """
    color = COLORS["accent_success"] if point_estimate > 0 else COLORS["accent_danger"]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=[ci_lower, ci_upper],
            y=[label, label],
            mode="lines",
            line=dict(color=color, width=6),
            showlegend=False,
            hoverinfo="skip",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[point_estimate],
            y=[label],
            mode="markers",
            marker=dict(color=color, size=14, line=dict(color=COLORS["bg_card"], width=2)),
            name="point estimate",
            hovertemplate=f"uplift: {point_estimate:.4f}<extra></extra>",
        )
    )
    fig.add_vline(x=0, line_width=1, line_dash="dash", line_color=COLORS["text_muted"])

    layout = _base_layout("95% confidence interval on uplift", height=220)
    layout["xaxis"] = dict(**_grid_axis(), tickformat=".2%", title="absolute uplift")
    layout["yaxis"] = dict(**_grid_axis(), showticklabels=False)
    layout["showlegend"] = False
    fig.update_layout(**layout)
    return fig


def posterior_density_chart(control_samples: np.ndarray, treatment_samples: np.ndarray) -> go.Figure:
    """Two overlapping posterior density curves - control in cyan, treatment
    in indigo, filled to a light alpha so the overlap region is still readable.
    """
    fig = go.Figure()

    for samples, name, color in [
        (control_samples, "control", COLORS["control"]),
        (treatment_samples, "treatment", COLORS["treatment"]),
    ]:
        kde = scipy_stats.gaussian_kde(samples)
        x_grid = np.linspace(samples.min(), samples.max(), 300)
        density = kde(x_grid)
        fig.add_trace(
            go.Scatter(
                x=x_grid,
                y=density,
                mode="lines",
                line=dict(color=color, width=2),
                fill="tozeroy",
                fillcolor=_hex_to_rgba(color, 0.15),
                name=name,
            )
        )

    layout = _base_layout("posterior distributions", height=340)
    layout["xaxis"] = dict(**_grid_axis(), tickformat=".1%", title="conversion rate")
    layout["yaxis"] = dict(**_grid_axis(), title="density")
    fig.update_layout(**layout)
    return fig


def _hex_to_rgba(hex_color: str, alpha: float) -> str:
    hex_color = hex_color.lstrip("#")
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r}, {g}, {b}, {alpha})"


def funnel_chart(funnel_df: pd.DataFrame) -> go.Figure:
    """Horizontal bar, step labels on the left, bar length proportional to
    conversion against the first step, drop-off annotated between bars.
    """
    steps = funnel_df["step"].tolist()
    counts = funnel_df["count"].tolist()
    conv_rates = funnel_df["conversion_rate"].tolist()

    drop_offs = funnel_df["drop_off_rate"].tolist()
    # drop-off lives in the same label as the count/conversion rate rather
    # than as a separate floating annotation - trying to position text
    # "between" two rows on a categorical axis fought the layout more than
    # it was worth, this reads just as clearly
    labels = [f"{counts[0]:,} ({conv_rates[0]:.1%})"] + [
        f"{c:,} ({r:.1%})  -{d:.0%} drop-off" for c, r, d in zip(counts[1:], conv_rates[1:], drop_offs[1:])
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=steps,
            x=counts,
            orientation="h",
            marker=dict(color=COLORS["accent_primary"]),
            text=labels,
            textposition="outside",
            textfont=dict(family=MONO_FAMILY, color=COLORS["text_primary"]),
            hovertemplate="%{y}: %{x:,}<extra></extra>",
        )
    )

    layout = _base_layout("conversion funnel", height=320)
    layout["xaxis"] = dict(**_grid_axis(), title="sessions")
    layout["yaxis"] = dict(**_grid_axis(), autorange="reversed")
    layout["showlegend"] = False
    fig.update_layout(**layout)
    return fig


def funnel_comparison_chart(funnel_by_variant_df: pd.DataFrame) -> go.Figure:
    """Control vs treatment funnels side by side, grouped horizontal bars."""
    fig = go.Figure()

    for variant, color in [("control", COLORS["control"]), ("treatment", COLORS["treatment"])]:
        sub = funnel_by_variant_df[funnel_by_variant_df["variant"] == variant]
        fig.add_trace(
            go.Bar(
                y=sub["step"],
                x=sub["conversion_rate"],
                orientation="h",
                name=variant,
                marker=dict(color=color),
                hovertemplate="%{y} - " + variant + ": %{x:.2%}<extra></extra>",
            )
        )

    layout = _base_layout("funnel by variant", height=340)
    layout["xaxis"] = dict(**_grid_axis(), tickformat=".0%", title="conversion rate (vs. first step)")
    layout["yaxis"] = dict(**_grid_axis(), autorange="reversed")
    layout["barmode"] = "group"
    fig.update_layout(**layout)
    return fig


def time_between_steps_boxplot(view_to_cart_minutes: pd.Series, cart_to_purchase_minutes: pd.Series) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Box(
            y=view_to_cart_minutes,
            name="view -> cart",
            marker=dict(color=COLORS["accent_primary"]),
            boxpoints=False,
        )
    )
    fig.add_trace(
        go.Box(
            y=cart_to_purchase_minutes,
            name="cart -> purchase",
            marker=dict(color=COLORS["accent_success"]),
            boxpoints=False,
        )
    )
    layout = _base_layout("time between steps", height=340)
    layout["yaxis"] = dict(**_grid_axis(), title="minutes")
    layout["xaxis"] = dict(**_grid_axis())
    layout["showlegend"] = False
    fig.update_layout(**layout)
    return fig


def sequential_monitoring_chart(days: list[int], llrs: list[float], upper_bound: float, lower_bound: float, current_day: int | None = None) -> go.Figure:
    """Test statistic trajectory over time, with the SPRT stopping boundaries
    drawn as flat reference lines and a neutral zone shaded between them.
    """
    fig = go.Figure()

    fig.add_hrect(
        y0=lower_bound, y1=upper_bound,
        fillcolor=COLORS["bg_border"], opacity=0.4, line_width=0,
    )
    fig.add_trace(
        go.Scatter(
            x=days, y=llrs, mode="lines+markers",
            line=dict(color=COLORS["accent_primary"], width=2),
            marker=dict(size=5),
            name="log-likelihood ratio",
            hovertemplate="day %{x}: %{y:.2f}<extra></extra>",
        )
    )
    fig.add_hline(y=upper_bound, line_color=COLORS["accent_success"], line_dash="dash", annotation_text="reject null (ship)")
    fig.add_hline(y=lower_bound, line_color=COLORS["accent_danger"], line_dash="dash", annotation_text="accept null (don't ship)")

    if current_day is not None:
        fig.add_vline(x=current_day, line_color=COLORS["text_muted"], line_dash="dot")

    layout = _base_layout("sequential test monitor", height=380)
    layout["xaxis"] = dict(**_grid_axis(), title="day")
    layout["yaxis"] = dict(**_grid_axis(), title="log-likelihood ratio")
    layout["showlegend"] = False
    fig.update_layout(**layout)
    return fig


def power_curve_chart(mdes: np.ndarray, curves: dict[float, list[int]]) -> go.Figure:
    """MDE on x, required sample size on y, one line per power level."""
    fig = go.Figure()
    line_colors = [COLORS["control"], COLORS["accent_primary"], COLORS["accent_success"]]

    for (power, sizes), color in zip(sorted(curves.items()), line_colors):
        fig.add_trace(
            go.Scatter(
                x=mdes, y=sizes, mode="lines",
                line=dict(color=color, width=2),
                name=f"{power:.0%} power",
                hovertemplate="mde %{x:.1%}: n=%{y:,}<extra></extra>",
            )
        )

    layout = _base_layout("sample size vs. minimum detectable effect", height=380)
    layout["xaxis"] = dict(**_grid_axis(), tickformat=".0%", title="relative MDE")
    layout["yaxis"] = dict(**_grid_axis(), title="required sample size per group")
    fig.update_layout(**layout)
    return fig


def retention_heatmap(matrix: pd.DataFrame) -> go.Figure:
    """Cohort week on Y, weeks since first visit on X, retention rate as color."""
    fig = go.Figure(
        data=go.Heatmap(
            z=matrix.values,
            x=[f"week {c}" for c in matrix.columns],
            y=[str(idx) for idx in matrix.index],
            colorscale=[[0, COLORS["bg_card"]], [1, COLORS["accent_primary"]]],
            hovertemplate="cohort %{y}, %{x}: %{z:.1%}<extra></extra>",
            colorbar=dict(tickformat=".0%", outlinewidth=0),
        )
    )
    layout = _base_layout("weekly cohort retention", height=380)
    layout["xaxis"] = dict(**_grid_axis(), title="weeks since first visit")
    layout["yaxis"] = dict(**_grid_axis(), title="cohort week", autorange="reversed")
    fig.update_layout(**layout)
    return fig
