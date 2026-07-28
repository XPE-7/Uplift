import pytest

from analysis.statistical.frequentist import detect_srm, run_frequentist_test


def test_large_lift_is_significant():
    # 20% relative lift on a 10% baseline with a decent sample - should come
    # back significant basically every time
    result = run_frequentist_test(
        control_conversions=1000, control_total=10000,
        treatment_conversions=1200, treatment_total=10000,
    )
    assert result.is_significant
    assert result.p_value < 0.05
    assert result.relative_uplift == pytest.approx(0.20, rel=0.01)


def test_identical_rates_not_significant():
    result = run_frequentist_test(
        control_conversions=500, control_total=5000,
        treatment_conversions=500, treatment_total=5000,
    )
    assert not result.is_significant
    assert result.p_value > 0.05


def test_confidence_interval_brackets_the_point_estimate():
    result = run_frequentist_test(
        control_conversions=1000, control_total=10000,
        treatment_conversions=1200, treatment_total=10000,
    )
    assert result.ci_lower < result.absolute_uplift < result.ci_upper
    # lift is big enough here that the CI shouldn't cross zero
    assert result.ci_lower > 0


def test_srm_flags_imbalanced_split():
    srm = detect_srm(control_total=6000, treatment_total=4000)
    assert srm["srm_detected"]


def test_srm_clean_on_balanced_split():
    srm = detect_srm(control_total=5011, treatment_total=4989)
    assert not srm["srm_detected"]
