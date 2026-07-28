from analysis.statistical.bayesian import run_bayesian_test


def test_large_lift_favors_treatment():
    result = run_bayesian_test(
        control_conversions=1000, control_total=10000,
        treatment_conversions=1200, treatment_total=10000,
        n_samples=5000,
    )
    assert result.prob_treatment_better > 0.95
    assert result.expected_loss < 0.01


def test_identical_rates_are_roughly_even():
    result = run_bayesian_test(
        control_conversions=500, control_total=5000,
        treatment_conversions=500, treatment_total=5000,
        n_samples=5000,
    )
    assert 0.35 < result.prob_treatment_better < 0.65


def test_safe_to_ship_respects_threshold():
    result = run_bayesian_test(
        control_conversions=1000, control_total=10000,
        treatment_conversions=1200, treatment_total=10000,
        n_samples=5000,
        loss_threshold=0.0,  # nothing clears a zero threshold
    )
    assert not result.safe_to_ship
