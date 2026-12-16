"""Pareto-smoothed importance sampling: numbers in, numbers out."""

import numpy as np

from posterior_approximations.contracts import ImportanceWeights


def fit_pareto_tail(tail_excess: np.ndarray) -> tuple[float, float]:
    """Shape and scale of a generalised Pareto (Zhang and Stephens, 2009).

    tail_excess: sorted ascending, positive.
    """
    tail_size = len(tail_excess)
    grid_size = 30 + int(tail_size**0.5)
    grid = np.arange(1, grid_size + 1)
    quartile = tail_excess[int(tail_size / 4 + 0.5) - 1]
    b = (1 - np.sqrt(grid_size / (grid - 0.5))) / (3 * quartile) + 1 / tail_excess[-1]
    shape_per_b = np.log1p(-b[:, None] * tail_excess).mean(axis=1)
    log_likelihood = tail_size * (np.log(-b / shape_per_b) - shape_per_b - 1)
    likelihood = np.exp(log_likelihood - log_likelihood.max())
    best_b = (b * likelihood).sum() / likelihood.sum()
    shape = np.log1p(-best_b * tail_excess).mean()
    scale = -shape / best_b
    shape_with_weak_prior = (shape * tail_size + 5) / (tail_size + 10)
    return float(shape_with_weak_prior), float(scale)


def pareto_smooth(log_ratios: np.ndarray) -> ImportanceWeights:
    """Smooth the largest weights (Vehtari, Simpson, Gelman, Yao and Gabry, 2024)."""
    log_weights = log_ratios - log_ratios.max()
    draw_count = len(log_weights)
    tail_size = int(min(0.2 * draw_count, 3 * draw_count**0.5))
    order = np.argsort(log_weights)
    tail, cutoff = order[-tail_size:], np.exp(log_weights[order[-tail_size - 1]])
    tail_excess = np.exp(log_weights[tail]) - cutoff

    has_no_tail = tail_excess[0] <= 0
    if has_no_tail:
        weights = np.exp(log_weights)
        return ImportanceWeights(weights / weights.sum(), float("inf"))

    shape, scale = fit_pareto_tail(tail_excess)
    quantile = (np.arange(1, tail_size + 1) - 0.5) / tail_size
    smoothed_tail = cutoff + scale * np.expm1(-shape * np.log1p(-quantile)) / shape
    weights = np.exp(log_weights)
    weights[tail] = np.minimum(smoothed_tail, 1.0)
    return ImportanceWeights(weights / weights.sum(), shape)
