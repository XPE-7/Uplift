"""Sample size and MDE math - the two questions everyone asks before launching
a test: how long is this going to take, and what's the smallest effect we could
actually catch.
"""

import numpy as np
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize

_power_analysis = NormalIndPower()


def required_sample_size(
    baseline_rate: float,
    mde: float,
    mde_type: str = "relative",
    power: float = 0.8,
    alpha: float = 0.05,
) -> int:
    """mde_type "relative" treats mde as a fraction of baseline (0.10 = 10% relative
    lift). "absolute" treats it as a straight percentage-point difference (0.02 = 2pp).
    Returns required sample size per group (control and treatment sized equally).
    """
    if mde_type == "relative":
        treatment_rate = baseline_rate * (1 + mde)
    elif mde_type == "absolute":
        treatment_rate = baseline_rate + mde
    else:
        raise ValueError(f"mde_type must be 'relative' or 'absolute', got {mde_type!r}")

    effect_size = proportion_effectsize(treatment_rate, baseline_rate)
    n = _power_analysis.solve_power(effect_size=effect_size, power=power, alpha=alpha, ratio=1.0, alternative="two-sided")
    return int(np.ceil(n))


def power_curve(
    baseline_rate: float,
    power_levels: tuple[float, ...] = (0.7, 0.8, 0.9),
    mde_range: tuple[float, float] = (0.005, 0.20),
    n_points: int = 40,
    alpha: float = 0.05,
) -> dict:
    """Sweeps relative MDE across mde_range and returns required sample size at
    each point for each power level - feeds the chart on the power calculator page.
    """
    mdes = np.linspace(mde_range[0], mde_range[1], n_points)
    curves = {
        power: [required_sample_size(baseline_rate, mde, "relative", power, alpha) for mde in mdes]
        for power in power_levels
    }
    return {"mdes": mdes, "curves": curves}
