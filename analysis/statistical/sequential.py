"""Sequential testing - lets you check results mid-experiment without inflating
your false positive rate the way naive repeated significance testing does.

Two stopping rules here. SPRT (Wald's original likelihood ratio test) is simple
and reacts fast. O'Brien-Fleming alpha spending is what most modern platforms
actually ship with, since it's deliberately conservative early and only gets
powerful once real data has accumulated - matches how teams actually want to
behave (don't stop on day-one noise, do stop confidently once there's enough).
"""

from dataclasses import dataclass

import numpy as np
from scipy import stats


@dataclass
class SPRTResult:
    log_likelihood_ratio: float
    upper_bound: float
    lower_bound: float
    decision: str  # "continue" | "reject_null" | "accept_null"


def run_sprt(conversions: int, total: int, p0: float, p1: float, alpha: float = 0.05, beta: float = 0.20) -> SPRTResult:
    """
    p0 - conversion rate under the null (no effect / baseline)
    p1 - conversion rate under the alternative (the effect worth detecting)
    """
    upper_bound = np.log((1 - beta) / alpha)
    lower_bound = np.log(beta / (1 - alpha))

    non_conversions = total - conversions
    llr = conversions * np.log(p1 / p0) + non_conversions * np.log((1 - p1) / (1 - p0))

    if llr >= upper_bound:
        decision = "reject_null"
    elif llr <= lower_bound:
        decision = "accept_null"
    else:
        decision = "continue"

    return SPRTResult(
        log_likelihood_ratio=float(llr),
        upper_bound=float(upper_bound),
        lower_bound=float(lower_bound),
        decision=decision,
    )


def run_sprt_series(daily_cumulative: list[tuple[int, int]], p0: float, p1: float, alpha: float = 0.05, beta: float = 0.20) -> list[SPRTResult]:
    """daily_cumulative - list of (conversions, total) as *cumulative* counts, one
    entry per day. Returns one SPRTResult per day so the trajectory can be plotted
    against the fixed upper/lower boundaries on the monitoring page.
    """
    return [run_sprt(conversions, total, p0, p1, alpha, beta) for conversions, total in daily_cumulative]


def obrien_fleming_boundary(information_fraction: float, alpha: float = 0.05) -> float:
    """Z-score boundary at a given information fraction (0 < t <= 1).

    Shrinks toward the fixed-sample z-critical value as t approaches 1 - very wide
    (conservative) early on, which is what makes it safe to peek without spending
    much of your alpha budget.
    """
    t = np.clip(information_fraction, 1e-6, 1.0)
    z_alpha = stats.norm.ppf(1 - alpha / 2)
    return float(z_alpha / np.sqrt(t))
