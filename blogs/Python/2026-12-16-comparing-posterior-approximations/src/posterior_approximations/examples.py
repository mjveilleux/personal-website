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
    (Panel("mu", "Average effect", -10, 20, (0, 10, 20)), Panel("tau", "School spread", 0, 30, (0, 10, 20, 30), True), Panel("theta[1]", "School A effect", -20, 40, (0, 20, 40))),
    "eight-schools.png",
)  # fmt: skip
RADON = Example(
    "Radon",
    (Panel("sd_a", "County spread", 0, 0.4, (0, 0.2, 0.4), True), Panel("sd_b", "Floor spread", 0, 0.9, (0, 0.3, 0.6, 0.9), True), Panel("sigma", "Noise", 0.64, 0.82, (0.65, 0.7, 0.75, 0.8))),
    "radon.png",
)  # fmt: skip


def estimate_density(draws: np.ndarray, grid: np.ndarray, panel: Panel) -> np.ndarray:
    """A smoothed histogram, scaled so its peak is 1. Heights are not comparable; place and width are."""
    smoothed = gaussian_kde(draws)
    density = smoothed(grid) + smoothed(-grid) if panel.is_positive else smoothed(grid)
    return density / density.max()


def fit_repeatedly(model: Any, parameter_names: list[str]) -> dict[str, tuple[FitResult, float]]:
    """Seed 1 of every strategy for its curve, and the median time over seeds."""
    fits = {}
    for strategy_name, strategy in STRATEGIES.items():
        results = [strategy.fit(model, seed, parameter_names) for seed in range(1, TIMING_REPEATS + 1)]
        fits[strategy_name] = (results[0], float(np.median([r.seconds for r in results])))
    return fits


def draw_example(example: Example, fits: dict[str, tuple[FitResult, float]], output: Path) -> None:
    """Sized for a phone: text stays readable when the figure is 340 pixels wide."""
    panel_width, column_step, row_step = 0.275, 0.345, 0.228
    figure = plt.figure(figsize=(5.2, 6.9))
    full_result, full_seconds = fits["full"]
    figure.patches.append(plt.Rectangle((0.015, 0.966), 0.045, 0.018, transform=figure.transFigure, color=CLAY))
    figure.text(0.075, 0.966, f"Full NUTS, {format_seconds(full_seconds)}", fontsize=11.5)
    figure.add_artist(plt.Line2D([0.70, 0.75], [0.975, 0.975], color=PINE, lw=2.4))
    figure.text(0.985, 0.966, "Faster method", fontsize=11.5, ha="right")
    cheaper = [name for name in STRATEGIES if name != "full"]
    for column, panel in enumerate(example.panels):
        left, grid = 0.0175 + column * column_step, np.linspace(panel.low, panel.high, 3000)
        edge = 0.015 * (panel.high - panel.low)      # room for the full width of a line at the edge
        full_density = estimate_density(full_result.draws[panel.parameter_name], grid, panel)
        figure.text(left + panel_width / 2, 0.912, panel.title, ha="center", fontsize=11, color=MUTED)
        for row, strategy_name in enumerate(cheaper):
            result, seconds = fits[strategy_name]
            bottom = 0.728 - row * row_step
            axis = figure.add_axes([left, bottom, panel_width, 0.118])
            axis.fill_between(grid, full_density, color=CLAY, lw=0)
            axis.plot(grid, estimate_density(result.draws[panel.parameter_name], grid, panel), color=PINE, lw=1.8, solid_joinstyle="round")
            axis.set(xlim=(panel.low - edge, panel.high + edge), ylim=(0, 1.06), yticks=[])
            axis.set_xticks(panel.ticks, [f"{tick:g}" for tick in panel.ticks])
            axis.tick_params(labelsize=9, length=2.5, color=LINE)
            for side in ("top", "left", "right"):
                axis.spines[side].set_visible(False)
            axis.spines["bottom"].set_color(LINE)
            if column == 0:
                figure.text(0.015, bottom + 0.132, STRATEGIES[strategy_name].label, fontsize=12.5, fontweight=600)
                figure.text(0.985, bottom + 0.132, format_seconds(seconds), fontsize=11.5, ha="right")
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
