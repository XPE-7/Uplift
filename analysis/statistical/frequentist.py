"""Two-variant frequentist testing - the first thing anyone reaches for.

Two-proportion z-test is the primary call. t-test and Mann-Whitney U ride along
as secondary checks - in practice they agree with the z-test except in small,
weird samples, which is more or less the point of running all three.
"""

from dataclasses import dataclass

import numpy as np
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest


@dataclass
class FrequentistResult:
    control_rate: float
    treatment_rate: float
    absolute_uplift: float
    relative_uplift: float
    p_value: float
    p_value_ttest: float
    p_value_mannwhitney: float
    ci_lower: float
    ci_upper: float
    is_significant: bool
    effect_size_h: float
    alpha: float


def run_frequentist_test(
    control_conversions: int,
    control_total: int,
    treatment_conversions: int,
    treatment_total: int,
    alpha: float = 0.05,
) -> FrequentistResult:
    control_rate = control_conversions / control_total
    treatment_rate = treatment_conversions / treatment_total

    absolute_uplift = treatment_rate - control_rate
    relative_uplift = absolute_uplift / control_rate if control_rate > 0 else float("nan")

    count = np.array([treatment_conversions, control_conversions])
    nobs = np.array([treatment_total, control_total])
    _, p_value = proportions_ztest(count, nobs)

    # wald CI on the difference - fine for the sample sizes this project deals with,
    # would switch to Wilson if this ever needed to hold up on small samples
    se = np.sqrt(
        treatment_rate * (1 - treatment_rate) / treatment_total
        + control_rate * (1 - control_rate) / control_total
    )
    z_crit = stats.norm.ppf(1 - alpha / 2)
    ci_lower = absolute_uplift - z_crit * se
    ci_upper = absolute_uplift + z_crit * se

    # t-test and mann-whitney want the raw 0/1 outcome arrays, not the aggregated
    # counts - rebuilding them from counts is a bit wasteful but keeps the public
    # signature simple (control_conversions/control_total is what dbt gives us anyway)
    control_arr = np.array([1] * control_conversions + [0] * (control_total - control_conversions))
    treatment_arr = np.array([1] * treatment_conversions + [0] * (treatment_total - treatment_conversions))
    _, p_ttest = stats.ttest_ind(treatment_arr, control_arr)
    _, p_mw = stats.mannwhitneyu(treatment_arr, control_arr, alternative="two-sided")

    # cohen's h - the standard effect size measure for comparing two proportions,
    # handles the fact that raw percentage-point differences aren't comparable
    # across different baseline rates
    phi_treatment = 2 * np.arcsin(np.sqrt(treatment_rate))
    phi_control = 2 * np.arcsin(np.sqrt(control_rate))
    effect_size_h = phi_treatment - phi_control

    return FrequentistResult(
        control_rate=control_rate,
        treatment_rate=treatment_rate,
        absolute_uplift=absolute_uplift,
        relative_uplift=relative_uplift,
        p_value=p_value,
        p_value_ttest=p_ttest,
        p_value_mannwhitney=p_mw,
        ci_lower=ci_lower,
        ci_upper=ci_upper,
        is_significant=p_value < alpha,
        effect_size_h=effect_size_h,
        alpha=alpha,
    )


def detect_srm(control_total: int, treatment_total: int, expected_ratio: float = 0.5, alpha: float = 0.001) -> dict:
    """Sample Ratio Mismatch check via chi-square goodness of fit.

    alpha defaults to 0.001 here, not the usual 0.05 - SRM checks run on every single
    experiment as a matter of course, and at 0.05 you'd flag something like 1 in 20
    perfectly healthy experiments on noise alone. 0.001 is the threshold Kohavi's team
    at Microsoft settled on for exactly this reason - it's specific to SRM, don't reuse
    it for the actual treatment effect test above.
    """
    total = control_total + treatment_total
    expected_control = total * expected_ratio
    expected_treatment = total * (1 - expected_ratio)

    chi2_stat, p_value = stats.chisquare(
        f_obs=[control_total, treatment_total],
        f_exp=[expected_control, expected_treatment],
    )

    return {
        "chi2_statistic": chi2_stat,
        "p_value": p_value,
        "srm_detected": p_value < alpha,
        "observed_ratio": control_total / total,
        "expected_ratio": expected_ratio,
        "alpha": alpha,
    }
