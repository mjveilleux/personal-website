"""Grade draws against the reference. Pure functions, no files and no sampler."""

import numpy as np
from scipy.stats import wasserstein_distance

from posterior_approximations.contracts import GradingPolicy, ParameterDraws, ParameterGrades


def grade_parameters(draws: ParameterDraws, reference: ParameterDraws) -> ParameterGrades:
    """Compare every parameter's draws with the reference, in reference sds."""
    names = tuple(reference)
    reference_sd = np.array([reference[name].std() for name in names])
    reference_mean = np.array([reference[name].mean() for name in names])
    return ParameterGrades(
        parameter_names=names,
        wasserstein=np.array([wasserstein_distance(draws[n], reference[n]) for n in names]) / reference_sd,
        mean_error=np.abs(np.array([draws[n].mean() for n in names]) - reference_mean) / reference_sd,
        spread_ratio=np.array([draws[n].std() for n in names]) / reference_sd,
    )


def is_badly_off(grades: ParameterGrades, policy: GradingPolicy) -> bool:
    """One bad parameter is enough."""
    has_bad_mean = grades.mean_error.max() > policy.max_mean_error
    is_too_wide = grades.spread_ratio.max() > policy.max_spread_ratio
    is_too_narrow = grades.spread_ratio.min() < 1 / policy.max_spread_ratio
    is_not_finite = not np.isfinite(grades.wasserstein).all()
    return bool(has_bad_mean or is_too_wide or is_too_narrow or is_not_finite)


def sample_reference(reference: ParameterDraws, draw_count: int, rng: np.random.Generator) -> ParameterDraws:
    """Independent draws from the reference: the best a method with draw_count draws can expect."""
    reference_size = len(next(iter(reference.values())))
    chosen = rng.choice(reference_size, draw_count, replace=False)
    return {name: values[chosen] for name, values in reference.items()}
