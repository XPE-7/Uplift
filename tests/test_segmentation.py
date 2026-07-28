import pandas as pd

from analysis.statistical.segmentation import run_segment_analysis


def test_bonferroni_correction_divides_alpha_by_segment_count():
    df = pd.DataFrame(
        [
            {"segment_value": "desktop", "variant": "control", "conversions": 500, "total": 5000},
            {"segment_value": "desktop", "variant": "treatment", "conversions": 600, "total": 5000},
            {"segment_value": "mobile", "variant": "control", "conversions": 200, "total": 5000},
            {"segment_value": "mobile", "variant": "treatment", "conversions": 210, "total": 5000},
        ]
    )
    result_df, corrected_alpha, n_comparisons = run_segment_analysis(df, alpha=0.05)

    assert n_comparisons == 2
    assert corrected_alpha == 0.025
    assert len(result_df) == 2


def test_bonferroni_can_flip_significance():
    # a segment that clears 0.05 uncorrected but not 0.05/4 corrected
    df = pd.DataFrame(
        [
            {"segment_value": s, "variant": v, "conversions": c, "total": 5000}
            for s in ["a", "b", "c", "d"]
            for v, c in [("control", 500), ("treatment", 500)]
        ]
    )
    # bump just one segment's treatment conversions to a borderline-significant level
    df.loc[(df["segment_value"] == "a") & (df["variant"] == "treatment"), "conversions"] = 565

    result_df, corrected_alpha, n_comparisons = run_segment_analysis(df, alpha=0.05)
    row = result_df[result_df["segment"] == "a"].iloc[0]

    assert row["significant_uncorrected"]
    assert not row["significant_bonferroni"]
