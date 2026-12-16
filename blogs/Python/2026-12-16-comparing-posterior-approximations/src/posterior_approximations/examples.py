"""Two posteriors up close: full NUTS in color, each cheaper strategy on top."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import gaussian_kde

from posterior_approximations import posteriordb
from posterior_approximations.benchmark import PROJECT
from posterior_approximations.contracts import FitResult
from posterior_approximations.strategies import STRATEGIES
from posterior_approximations.style import CLAY, LINE, MUTED, PINE, format_seconds, plt

TIMING_REPEATS = 7


@dataclass(frozen=True)
class Panel:
    parameter_name: str
    title: str
    low: float
    high: float
    ticks: tuple[float, ...]
    is_positive: bool = False                        # a scale: reflect the density at zero


@dataclass(frozen=True)
class Example:
    name: str
    panels: tuple[Panel, ...]
    output_name: str


EIGHT_SCHOOLS = Example(
    "Eight schools",
    (Panel("mu", "Average effect", -8, 17, (0, 10)), Panel("tau", "School spread", 0, 16, (0, 5, 10, 15), True), Panel("theta[1]", "School A effect", -14, 28, (0, 20))),
    "eight-schools.png",
)  # fmt: skip
RADON = Example(
    "Radon",
    (Panel("sd_a", "County spread", 0, 0.34, (0, 0.1, 0.2, 0.3), True), Panel("sd_b", "Floor spread", 0, 0.85, (0, 0.4, 0.8), True), Panel("sigma", "Noise", 0.65, 0.81, (0.7, 0.8))),
    "radon.png",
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
    """Sized for a phone: text stays readable when the figure is 340 pixels wide."""
    figure = plt.figure(figsize=(5.2, 6.7))
    full_result, full_seconds = fits["full"]
    figure.patches.append(plt.Rectangle((0.01, 0.969), 0.045, 0.018, transform=figure.transFigure, color=CLAY))
    figure.text(0.07, 0.969, f"Full NUTS, {format_seconds(full_seconds)}", fontsize=11.5)
    figure.add_artist(plt.Line2D([0.55, 0.60], [0.978, 0.978], color=PINE, lw=2.4))
    figure.text(0.615, 0.969, "Faster method", fontsize=11.5)
    cheaper = [name for name in STRATEGIES if name != "full"]
    for column, panel in enumerate(example.panels):
        left, grid = 0.015 + column * 0.335, np.linspace(panel.low, panel.high, 600)
        full_density = estimate_density(full_result.draws[panel.parameter_name], grid, panel)
        tallest = 2.2 * full_density.max()
        figure.text(left + 0.155, 0.915, panel.title, ha="center", fontsize=11, color=MUTED)
        for row, strategy_name in enumerate(cheaper):
            result, seconds = fits[strategy_name]
            bottom = 0.735 - row * 0.232
            axis = figure.add_axes([left, bottom, 0.31, 0.115])
            density = estimate_density(result.draws[panel.parameter_name], grid, panel)
            axis.fill_between(grid, full_density, color=CLAY, lw=0)
            axis.plot(grid, np.minimum(density, tallest * 1.2), color=PINE, lw=1.9)
            axis.set(xlim=(panel.low, panel.high), ylim=(0, min(max(full_density.max(), density.max()) * 1.1, tallest)), yticks=[])
            axis.set_xticks(panel.ticks, [f"{tick:g}" for tick in panel.ticks])
            axis.tick_params(labelsize=9.5, length=2.5, color=LINE)
            for side in ("top", "left", "right"):
                axis.spines[side].set_visible(False)
            axis.spines["bottom"].set_color(LINE)
            if column == 0:
                figure.text(0.01, bottom + 0.128, STRATEGIES[strategy_name].label, fontsize=12.5, fontweight=600)
                figure.text(0.99, bottom + 0.128, format_seconds(seconds), fontsize=11.5, ha="right")
    figure.savefig(output, dpi=260, transparent=True)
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
            print(example.name, strategy_name, format_seconds(seconds), {n: f"{d.mean():.2f} ± {d.std():.2f}" for n, d in result.draws.items()}, dict(result.diagnostics))


if __name__ == "__main__":
    main()
