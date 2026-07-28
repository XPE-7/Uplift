"""Bayesian A/B test via a Beta-Binomial conjugate model.

Not using a hierarchical model on purpose - for a plain two-arm comparison the
conjugate update has a closed form, so PyMC's real job here is just handing back
posterior samples to plot, not doing heavy inference. Priors are updated by hand
(alpha + successes, beta + failures) and pm.draw() pulls samples straight from
that - no MCMC needed since there's nothing to infer.
"""

from dataclasses import dataclass

import numpy as np
import pytensor

# this box has a stale PYTENSOR_FLAGS env var pointing at a g++ that can't
# produce 64-bit output, which breaks pytensor's C compilation path. setting
# the config object directly (rather than the env var) is the only thing that
# actually overrides it, since the env var is already set by the time this
# module runs. the beta-binomial model is tiny so the pure-python linker
# costs nothing.
pytensor.config.cxx = ""
pytensor.config.mode = "FAST_COMPILE"

import pymc as pm  # noqa: E402 - has to come after the config override above


@dataclass
class BayesianResult:
    control_posterior: np.ndarray
    treatment_posterior: np.ndarray
    prob_treatment_better: float
    expected_loss: float
    ci_lower: float
    ci_upper: float
    safe_to_ship: bool


def run_bayesian_test(
    control_conversions: int,
    control_total: int,
    treatment_conversions: int,
    treatment_total: int,
    prior_alpha: float = 1.0,
    prior_beta: float = 1.0,
    n_samples: int = 1000,
    loss_threshold: float = 0.001,
) -> BayesianResult:
    control_alpha = prior_alpha + control_conversions
    control_beta = prior_beta + (control_total - control_conversions)
    treatment_alpha = prior_alpha + treatment_conversions
    treatment_beta = prior_beta + (treatment_total - treatment_conversions)

    with pm.Model():
        theta_control = pm.Beta("theta_control", alpha=control_alpha, beta=control_beta)
        theta_treatment = pm.Beta("theta_treatment", alpha=treatment_alpha, beta=treatment_beta)
        control_samples, treatment_samples = pm.draw([theta_control, theta_treatment], draws=n_samples)

    diff = treatment_samples - control_samples
    prob_treatment_better = float(np.mean(diff > 0))

    # expected loss = how much conversion rate you'd give up, on average, if you
    # shipped treatment and control was actually better - the standard bayesian
    # decision rule for "is it safe to ship" (Stucchio's loss framework)
    expected_loss = float(np.mean(np.maximum(control_samples - treatment_samples, 0)))

    ci_lower, ci_upper = np.percentile(diff, [2.5, 97.5])

    # expected loss alone isn't enough to call something "safe to ship" - when
    # both arms are close together, the loss can look tiny even while control
    # is heavily favored, since there's not much to lose either way. requiring
    # treatment to actually be the likelier winner too avoids a green light on
    # an arm that's probably worse
    safe_to_ship = expected_loss < loss_threshold and prob_treatment_better > 0.5

    return BayesianResult(
        control_posterior=control_samples,
        treatment_posterior=treatment_samples,
        prob_treatment_better=prob_treatment_better,
        expected_loss=expected_loss,
        ci_lower=float(ci_lower),
        ci_upper=float(ci_upper),
        safe_to_ship=safe_to_ship,
    )
