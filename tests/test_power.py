from analysis.statistical.power import power_curve, required_sample_size


def test_larger_mde_needs_fewer_samples():
    n_small_effect = required_sample_size(baseline_rate=0.10, mde=0.05)
    n_large_effect = required_sample_size(baseline_rate=0.10, mde=0.30)
    assert n_large_effect < n_small_effect


def test_higher_power_needs_more_samples():
    n_80 = required_sample_size(baseline_rate=0.10, mde=0.10, power=0.8)
    n_90 = required_sample_size(baseline_rate=0.10, mde=0.10, power=0.9)
    assert n_90 > n_80


def test_absolute_vs_relative_mde():
    # 0.05 relative on a 10% baseline is a 0.5pp lift - same as an absolute 0.005 MDE
    n_relative = required_sample_size(baseline_rate=0.10, mde=0.05, mde_type="relative")
    n_absolute = required_sample_size(baseline_rate=0.10, mde=0.005, mde_type="absolute")
    assert n_relative == n_absolute


def test_power_curve_shrinks_monotonically():
    curve = power_curve(baseline_rate=0.10, power_levels=(0.8,), mde_range=(0.01, 0.20), n_points=10)
    sizes = curve["curves"][0.8]
    assert all(sizes[i] >= sizes[i + 1] for i in range(len(sizes) - 1))
