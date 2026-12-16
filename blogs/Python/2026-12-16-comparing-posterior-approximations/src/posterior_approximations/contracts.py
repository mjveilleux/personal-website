"""The contracts between steps. Every step takes these in and gives these out."""

from collections.abc import Mapping
from dataclasses import dataclass, field

import numpy as np

# Parameter name as posteriordb writes it, e.g. "theta[3]" -> its draws.
ParameterDraws = Mapping[str, np.ndarray]


@dataclass(frozen=True)
class FitResult:
    """What every strategy returns, whatever it did to get there."""

    draws: ParameterDraws
    seconds: float                                   # the fitting call only
    diagnostics: Mapping[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class GradingPolicy:
    """When a fit counts as badly off. Set before the benchmark was run."""

    max_mean_error: float = 1.0                      # in reference standard deviations
    max_spread_ratio: float = 2.0                    # too wide or too narrow by this factor


@dataclass(frozen=True)
class ParameterGrades:
    """One entry per parameter, in the order of parameter_names."""

    parameter_names: tuple[str, ...]
    wasserstein: np.ndarray                          # distance to the reference, in its sds
    mean_error: np.ndarray                           # |mean - reference mean|, in its sds
    spread_ratio: np.ndarray                         # sd / reference sd


@dataclass(frozen=True)
class ImportanceWeights:
    weights: np.ndarray                              # sum to 1
    pareto_k: float                                  # above 0.7, do not trust the weights


@dataclass(frozen=True)
class FitTask:
    """One cell of the benchmark."""

    posterior_name: str
    strategy_name: str
    seed: int


@dataclass(frozen=True)
class BenchmarkRow:
    """One line of results/fits.csv."""

    posterior_name: str
    strategy_name: str
    seed: int
    is_badly_off: bool
    seconds: float | None = None
    parameter_count: int | None = None
    average_wasserstein: float | None = None
    worst_wasserstein: float | None = None
    worst_parameter: str | None = None
    worst_mean_error: float | None = None
    narrowest_spread_ratio: float | None = None
    widest_spread_ratio: float | None = None
    divergences: float | None = None
    largest_r_hat: float | None = None               # NUTS only: do the chains agree?
    pareto_k: float | None = None
    error: str | None = None
