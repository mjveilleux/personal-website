"""The strategies: five interchangeable ways to turn a Stan model into draws.

Each one is a frozen dataclass of its settings with a single method, fit. The
benchmark only knows the FittingStrategy interface, so adding a sixth means
writing one class and adding one line to STRATEGIES.
"""

import time
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Protocol

import numpy as np

from posterior_approximations.contracts import FitResult, ParameterDraws
from posterior_approximations.convergence import split_r_hat
from posterior_approximations.importance import pareto_smooth


class FittingStrategy(Protocol):
    @property
    def label(self) -> str: ...

    @property
    def settings(self) -> str: ...

    def fit(self, model: Any, seed: int, parameter_names: Iterable[str]) -> FitResult: ...


def extract_draws(stan_fit: Any, parameter_names: Iterable[str]) -> ParameterDraws:
    """Pull posteriordb-style names such as "theta[3]" or "x[1,2]" out of a Stan fit."""

    def extract_one(name: str) -> np.ndarray:
        variable, _, index = name.partition("[")
        values = np.asarray(stan_fit.stan_variable(variable), dtype=float)
        position = tuple(int(i) - 1 for i in index.rstrip("]").split(",")) if index else ()
        return values[(slice(None), *position)].reshape(-1)

    return {name: extract_one(name) for name in parameter_names}


@dataclass(frozen=True)
class NutsStrategy:
    """Stan's NUTS. Full, short and tiny differ only in these three numbers."""

    label: str
    chains: int
    warmup: int
    draws_per_chain: int

    @property
    def settings(self) -> str:
        return f"{self.chains} chains, {self.warmup:,} warm-up + {self.draws_per_chain:,} draws"

    def fit(self, model: Any, seed: int, parameter_names: Iterable[str]) -> FitResult:
        started = time.perf_counter()
        stan_fit = model.sample(
            seed=seed, chains=self.chains, warmup=self.warmup, samples=self.draws_per_chain,
            parallel_chains=1, refresh=0, show_messages=False,
        )  # fmt: skip
        seconds = time.perf_counter() - started
        draws = extract_draws(stan_fit, parameter_names)
        diagnostics = {
            "divergences": float(np.sum(stan_fit.divergences)),
            "largest_r_hat": max(split_r_hat(values.reshape(self.chains, -1)) for values in draws.values()),
        }
        return FitResult(draws, seconds, diagnostics)


@dataclass(frozen=True)
class PathfinderStrategy:
    """Stan's Pathfinder, several paths pooled by Pareto-smoothed importance resampling."""

    label: str = "Pathfinder"
    paths: int = 4
    draws_per_path: int = 1000
    draws_kept: int = 1000

    @property
    def settings(self) -> str:
        return f"{self.paths} paths, {self.draws_kept:,} draws kept"

    def fit(self, model: Any, seed: int, parameter_names: Iterable[str]) -> FitResult:
        started = time.perf_counter()
        path_fits, failures = [], []
        for path in range(self.paths):
            try:
                path_seed = 100 * seed + path
                path_fits.append(model.pathfinder(seed=path_seed, draws=self.draws_per_path, show_messages=False))
            except RuntimeError as failure:          # one lost path is normal; losing all is not
                failures.append(failure)
        if not path_fits:
            raise failures[-1]

        log_ratios = np.concatenate([np.ravel(f["lp__"]) - np.ravel(f["lp_approx__"]) for f in path_fits])
        log_ratios = np.where(np.isfinite(log_ratios), log_ratios, -np.inf)
        importance = pareto_smooth(log_ratios)
        rng = np.random.default_rng(seed)
        kept = rng.choice(len(log_ratios), self.draws_kept, p=importance.weights)
        seconds = time.perf_counter() - started

        names = list(parameter_names)
        draws_by_path = [extract_draws(f, names) for f in path_fits]
        pooled = {name: np.concatenate([draws[name] for draws in draws_by_path])[kept] for name in names}
        return FitResult(pooled, seconds, {"pareto_k": importance.pareto_k})


@dataclass(frozen=True)
class VariationalStrategy:
    """Stan's mean-field ADVI."""

    label: str = "Variational"
    draws: int = 1000

    @property
    def settings(self) -> str:
        return f"mean-field ADVI, {self.draws:,} draws"

    def fit(self, model: Any, seed: int, parameter_names: Iterable[str]) -> FitResult:
        started = time.perf_counter()
        stan_fit = model.variational(seed=seed, draws=self.draws, show_messages=False)
        seconds = time.perf_counter() - started
        return FitResult(extract_draws(stan_fit, parameter_names), seconds)


STRATEGIES: Mapping[str, FittingStrategy] = {
    "full": NutsStrategy("Full NUTS", chains=4, warmup=1000, draws_per_chain=1000),
    "short": NutsStrategy("Short NUTS", chains=2, warmup=100, draws_per_chain=100),
    "tiny": NutsStrategy("Tiny NUTS", chains=2, warmup=50, draws_per_chain=50),
    "pathfinder": PathfinderStrategy(),
    "variational": VariationalStrategy(),
}
