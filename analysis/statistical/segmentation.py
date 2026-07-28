"""Breaks an experiment result down by user segment (device, user type, price
tier, whatever) and runs the frequentist test on each slice separately.

The part that's easy to skip: running k tests on subsets of the same experiment
inflates your false positive rate if you don't correct for it. Bonferroni is the
blunt-instrument fix - divide alpha by the number of segments compared - and it's
applied here by default rather than left as an afterthought.
"""

import pandas as pd

from analysis.statistical.frequentist import run_frequentist_test


def run_segment_analysis(segment_df: pd.DataFrame, alpha: float = 0.05) -> tuple[pd.DataFrame, float, int]:
    """segment_df needs one row per (segment_value, variant) with columns
    ['segment_value', 'variant', 'conversions', 'total'].

    Returns (results_df, corrected_alpha, n_comparisons). results_df carries both
    significant_uncorrected and significant_bonferroni so the UI can show what
    changes once the correction is applied - that contrast is the whole point.
    """
    segments = segment_df["segment_value"].unique()
    n_comparisons = len(segments)
    corrected_alpha = alpha / n_comparisons if n_comparisons else alpha

    rows = []
    for segment in segments:
        sub = segment_df[segment_df["segment_value"] == segment]
        control = sub[sub["variant"] == "control"]
        treatment = sub[sub["variant"] == "treatment"]
        if control.empty or treatment.empty:
            continue

        result = run_frequentist_test(
            control_conversions=int(control["conversions"].iloc[0]),
            control_total=int(control["total"].iloc[0]),
            treatment_conversions=int(treatment["conversions"].iloc[0]),
            treatment_total=int(treatment["total"].iloc[0]),
            alpha=corrected_alpha,
        )
        rows.append(
            {
                "segment": segment,
                "control_rate": result.control_rate,
                "treatment_rate": result.treatment_rate,
                "relative_uplift": result.relative_uplift,
                "p_value": result.p_value,
                "significant_uncorrected": result.p_value < alpha,
                "significant_bonferroni": result.p_value < corrected_alpha,
            }
        )

    return pd.DataFrame(rows), corrected_alpha, n_comparisons
