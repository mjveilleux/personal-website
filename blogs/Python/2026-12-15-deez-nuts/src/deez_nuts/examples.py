"""Two posteriors up close: full NUTS in gray, each cheaper strategy on top."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import gaussian_kde

from deez_nuts import posteriordb
from deez_nuts.benchmark import PROJECT
from deez_nuts.contracts import FitResult
from deez_nuts.strategies import STRATEGIES
from deez_nuts.style import BLUE, GRAY, LINE, MUTED, format_seconds, plt

TIMING_REPEATS = 7


@dataclass(frozen=True)
class Panel:
    parameter_name: str
    title: str
    low: float
    high: float
    is_positive: bool = False                        # a scale: reflect the density at zero


@dataclass(frozen=True)
class Example:
    title: str
    subtitle: str
    panels: tuple[Panel, ...]
    output_name: str


EIGHT_SCHOOLS = Example(
    "Eight schools", "Non-centered hierarchical model, 8 schools, 10 parameters",
    (Panel("mu", "Average effect (mu)", -8, 17), Panel("tau", "Spread between schools (tau)", 0, 16, True), Panel("theta[1]", "Effect in school A", -14, 28)),
    "deez-nuts-eight-schools.png",
)  # fmt: skip
RADON = Example(
    "Radon, varying intercepts and slopes", "919 Minnesota homes, 85 counties, 176 parameters",
    (Panel("sd_a", "Spread: county intercepts", 0, 0.34, True), Panel("sd_b", "Spread: county floor effects", 0, 0.85, True), Panel("sigma", "Noise (sigma)", 0.65, 0.81)),
    "deez-nuts-radon.png",
)  # fmt: skip


def estimate_density(draws: np.ndarray, grid: np.ndarray, panel: Panel) -> np.ndarray:
    density = gaussian_kde(draws)
    return density(grid) + density(-grid) if panel.is_positive else density(grid)


def fit_repeatedly(model: Any, parameter_names: list[str]) -> dict[str, tuple[FitResult, float]]:
    """Seed 1 of every strategy for its curve, and the median time over seeds."""
    fits = {}
    for strategy_name, strategy in STRATEGIES.items():
        results = [strategy.fit(model, seed, parameter_names) for seed in range(1, TIMING_REPEATS + 1)]
        fits[strategy_name] = (results[0], float(np.median([r.seconds for r in results])))
    return fits


def draw_example(example: Example, fits: dict[str, tuple[FitResult, float]], output: Path) -> None:
    figure = plt.figure(figsize=(9, 11.6))
    full_result, full_seconds = fits["full"]
    figure.text(0.05, 0.968, example.title, fontsize=18, fontweight="bold")
    figure.text(0.05, 0.944, example.subtitle, fontsize=12, color=MUTED)
    figure.patches.append(plt.Rectangle((0.05, 0.912), 0.03, 0.013, transform=figure.transFigure, color=GRAY))
    figure.text(0.09, 0.912, f"Full NUTS: {STRATEGIES['full'].settings}, {format_seconds(full_seconds)}", fontsize=12)
    figure.add_artist(plt.Line2D([0.73, 0.76], [0.918, 0.918], color=BLUE, lw=2.6))
    figure.text(0.77, 0.912, "Cheaper method", fontsize=12)
    cheaper = [name for name in STRATEGIES if name != "full"]
    for column, panel in enumerate(example.panels):
        left, grid = 0.05 + column * 0.313, np.linspace(panel.low, panel.high, 600)
        full_density = estimate_density(full_result.draws[panel.parameter_name], grid, panel)
        tallest = 2.4 * full_density.max()
        figure.text(left + 0.1375, 0.878, panel.title, ha="center", fontsize=13)
        for row, strategy_name in enumerate(cheaper):
            result, seconds = fits[strategy_name]
            bottom = 0.690 - row * 0.197
            axis = figure.add_axes([left, bottom, 0.275, 0.115])
            density = estimate_density(result.draws[panel.parameter_name], grid, panel)
            axis.fill_between(grid, full_density, color=GRAY, lw=0)
            axis.plot(grid, np.minimum(density, tallest * 1.2), color=BLUE, lw=2.2)
            axis.set(xlim=(panel.low, panel.high), ylim=(0, min(max(full_density.max(), density.max()) * 1.1, tallest)), yticks=[])
            axis.tick_params(labelsize=11, length=3)
            for side in ("top", "left", "right"):
                axis.spines[side].set_visible(False)
            axis.spines["bottom"].set_color(LINE)
            if density.max() > tallest:
                axis.text(0.98, 0.95, "peak cut off", transform=axis.transAxes, ha="right", va="top", fontsize=10, color=MUTED)
            if column == 0:
                strategy = STRATEGIES[strategy_name]
                figure.text(0.05, bottom + 0.138, strategy.label, fontsize=14, fontweight="bold")
                figure.text(0.22, bottom + 0.1385, strategy.settings, fontsize=11.5, color=MUTED)
                figure.text(0.951, bottom + 0.138, f"{format_seconds(seconds)}  ({full_seconds / seconds:.0f}x faster)", fontsize=12.5, ha="right")
    figure.text(0.05, 0.022, f"Curves are one run each, seed 1. Times are medians of {TIMING_REPEATS} runs on one core, chains one after another.", fontsize=10, color=MUTED)
    figure.savefig(output, dpi=160)
    plt.close(figure)


def main() -> None:
    import stanli

    database = posteriordb.fetch(PROJECT / "posteriordb")
    models = {
        EIGHT_SCHOOLS: posteriordb.load_model(database, "eight_schools-eight_schools_noncentered"),
        RADON: stanli.Model(stan_file=str(PROJECT / "models" / "radon_varying_slopes.stan"), data=str(posteriordb.unpack_data(database, "radon_mn"))),
    }
    for example, model in models.items():
        names = [panel.parameter_name for panel in example.panels]
        fits = fit_repeatedly(model, names)
        draw_example(example, fits, PROJECT / "results" / example.output_name)
        for strategy_name, (result, seconds) in fits.items():
            print(example.title, strategy_name, format_seconds(seconds), {n: f"{d.mean():.2f} ± {d.std():.2f}" for n, d in result.draws.items()}, dict(result.diagnostics))


if __name__ == "__main__":
    main()
