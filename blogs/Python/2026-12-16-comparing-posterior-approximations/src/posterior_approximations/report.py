"""Tables and the summary figure, from results/fits.csv. Fits nothing."""

import csv
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from posterior_approximations import posteriordb
from posterior_approximations.benchmark import PROJECT, RESULTS
from posterior_approximations.contracts import ParameterDraws
from posterior_approximations.grading import grade_parameters, sample_reference
from posterior_approximations.strategies import STRATEGIES
from posterior_approximations.style import INK, LINE, PINE, RUST, SAND, format_seconds, plt


@dataclass(frozen=True)
class StrategyOnPosterior:
    """Ten seeds of one strategy on one posterior."""

    posterior_name: str
    strategy_name: str
    typical_error: float                             # median over seeds; infinite if most gave no answer
    typical_seconds: float
    seeds: int
    badly_off_seeds: int
    no_answer_seeds: int
    flagged_seeds: int                               # Pathfinder only: Pareto k over 0.7
    flagged_or_bad_parameter: str


def number(text: str, missing: float) -> float:
    return float(text) if text else missing


def summarise_posterior(posterior_name: str, strategy_name: str, rows: Sequence[dict[str, str]]) -> StrategyOnPosterior:
    bad_parameters = [r["worst_parameter"] for r in rows if r["is_badly_off"] == "True" and r["worst_parameter"]]
    return StrategyOnPosterior(
        posterior_name, strategy_name,
        typical_error=float(np.median([number(r["average_wasserstein"], np.inf) for r in rows])),
        typical_seconds=float(np.nanmedian([number(r["seconds"], np.nan) for r in rows])) if any(r["seconds"] for r in rows) else np.nan,
        seeds=len(rows),
        badly_off_seeds=sum(r["is_badly_off"] == "True" for r in rows),
        no_answer_seeds=sum(bool(r["error"]) for r in rows),
        flagged_seeds=sum(number(r["pareto_k"], 0) > 0.7 for r in rows),
        flagged_or_bad_parameter=max(set(bad_parameters), key=bad_parameters.count) if bad_parameters else "",
    )  # fmt: skip


def perfect_error(reference: ParameterDraws, draw_count: int, repeats: int = 10) -> float:
    """Typical error of draw_count independent draws from the reference itself."""
    errors = [grade_parameters(sample_reference(reference, draw_count, np.random.default_rng(i)), reference).wasserstein.mean() for i in range(repeats)]
    return float(np.median(errors))


def headline_table(summaries: Sequence[StrategyOnPosterior]) -> str:
    full_seconds = {s.posterior_name: s.typical_seconds for s in summaries if s.strategy_name == "full"}
    lines = ["| Method | Typical error | Typical speedup | Fits badly off | Models ever badly off |", "| --- | --- | --- | --- | --- |"]
    for strategy_name, strategy in STRATEGIES.items():
        mine = [s for s in summaries if s.strategy_name == strategy_name]
        error = np.median([s.typical_error for s in mine])
        speedup = np.nanmedian([full_seconds[s.posterior_name] / s.typical_seconds for s in mine])
        bad, fits = sum(s.badly_off_seeds for s in mine), sum(s.seeds for s in mine)
        lines.append(f"| {strategy.label} | {error:.2f} | {speedup:.0f}x | {bad / fits:.1%} ({bad} of {fits}) | {sum(s.badly_off_seeds > 0 for s in mine)} of {len(mine)} |")
    return "\n".join(lines)


def alarm_table(rows: Sequence[dict[str, str]]) -> str:
    """Does each method's own diagnostic tell you when the fit is bad?"""
    alarms = {"full": ("largest_r_hat", 1.1), "short": ("largest_r_hat", 1.1), "tiny": ("largest_r_hat", 1.1), "pathfinder": ("pareto_k", 0.7)}
    lines = ["| Method | Alarm | Bad fits caught | Fits that passed | Bad fits among them |", "| --- | --- | --- | --- | --- |"]
    for strategy_name, (column, limit) in alarms.items():
        answered = [r for r in rows if r["strategy_name"] == strategy_name and not r["error"]]
        passed = [r for r in answered if float(r[column]) < limit]
        bad = [r for r in answered if r["is_badly_off"] == "True"]
        missed = [r for r in passed if r["is_badly_off"] == "True"]
        name = "R-hat over 1.1" if column == "largest_r_hat" else "Pareto k over 0.7"
        lines.append(f"| {STRATEGIES[strategy_name].label} | {name} | {len(bad) - len(missed)} of {len(bad)} | {len(passed)} of {len(answered)} | {len(missed)} |")
    return "\n".join(lines)


def trouble_table(summaries: Sequence[StrategyOnPosterior]) -> str:
    """Every posterior where something went badly off, seeds out of ten."""
    lines = ["| Model | " + " | ".join(s.label for s in STRATEGIES.values()) + " |", "| --- |" + " --- |" * len(STRATEGIES)]
    by_cell = {(s.posterior_name, s.strategy_name): s for s in summaries}
    for name in sorted({s.posterior_name for s in summaries}):
        cells = [by_cell[name, strategy_name] for strategy_name in STRATEGIES]
        if any(c.badly_off_seeds for c in cells):
            lines.append(f"| {name} | " + " | ".join(f"{c.badly_off_seeds}" + (f" ({c.no_answer_seeds} no answer)" if c.no_answer_seeds else "") + (f" [{c.flagged_or_bad_parameter}]" if c.flagged_or_bad_parameter else "") for c in cells) + " |")
    return "\n".join(lines)


def draw_error_figure(summaries: Sequence[StrategyOnPosterior], output: Path) -> None:
    """One dot per model, one row per method. Sized for a phone, like the example figures."""
    figure = plt.figure(figsize=(5.2, 5.3))
    axis = figure.add_axes([0.015, 0.105, 0.97, 0.80])
    largest_shown, beyond = 100.0, 190.0             # a few errors run to the billions; they share the 100+ column
    rng = np.random.default_rng(0)
    for row, (strategy_name, strategy) in enumerate(STRATEGIES.items()):
        mine = [s for s in summaries if s.strategy_name == strategy_name]
        typical = np.array([s.typical_error for s in mine])
        shown = np.where(typical > largest_shown, beyond, typical)
        is_mostly_bad = np.array([s.badly_off_seeds > s.seeds / 2 for s in mine])
        height = row + rng.uniform(-0.17, 0.17, len(mine))
        axis.axhline(row + 0.27, color=LINE, linewidth=0.7, zorder=0)
        for chosen, color, marker in ((~is_mostly_bad, PINE, "o"), (is_mostly_bad, RUST, "D")):
            axis.scatter(shown[chosen], height[chosen], s=26 if marker == "o" else 21, color=color, marker=marker, alpha=0.8, linewidths=0.6, edgecolors=SAND, zorder=2)
        axis.plot([np.median(typical)] * 2, [row - 0.25, row + 0.25], color=INK, linewidth=2.4, zorder=3)
        axis.text(0, row - 0.37, strategy.label, fontsize=12.5, fontweight=600, transform=axis.get_yaxis_transform(), va="center")
        axis.text(1, row - 0.37, f"median {np.median(typical):.2f}", fontsize=11, transform=axis.get_yaxis_transform(), ha="right", va="center")
    axis.set(xscale="log", xlim=(0.017, 260), ylim=(len(STRATEGIES) - 0.68, -0.55), yticks=[])
    axis.set_xticks([0.02, 0.1, 1, 10, beyond], ["0.02", "0.1", "1", "10", "100+"])
    axis.minorticks_off()
    axis.tick_params(labelsize=9.5, length=2.5, color=LINE)
    axis.set_xlabel("Error, in posterior standard deviations (log scale)", fontsize=10.5)
    for side in ("top", "right", "left"):
        axis.spines[side].set_visible(False)
    axis.spines["bottom"].set_color(LINE)
    for x, color, marker, label in ((0.03, PINE, "o", "One model"), (0.31, RUST, "D", "Bad in most seeds")):
        axis.scatter([x], [0.969], s=30, color=color, marker=marker, transform=figure.transFigure, clip_on=False)
        figure.text(x + 0.025, 0.969, label, fontsize=11, va="center")
    figure.add_artist(plt.Line2D([0.825, 0.825], [0.957, 0.981], color=INK, linewidth=2.4))
    figure.text(0.85, 0.969, "Median", fontsize=11, va="center")
    figure.savefig(output, dpi=260, transparent=True)
    plt.close(figure)


def main() -> None:
    with RESULTS.open() as file:
        rows = list(csv.DictReader(file))
    names = sorted({r["posterior_name"] for r in rows})
    grouped: dict[tuple[str, str], list[dict[str, str]]] = {}
    for row in rows:
        grouped.setdefault((row["posterior_name"], row["strategy_name"]), []).append(row)
    summaries = [summarise_posterior(*key, group) for key, group in grouped.items()]

    database = posteriordb.fetch(PROJECT / "posteriordb")
    references = [posteriordb.read_reference(database, name) for name in names]
    perfect = {n: float(np.median([perfect_error(r, n) for r in references])) for n in (100, 200)}

    tables = "\n\n".join([
        f"{len(rows)} fits, {len(names)} models. Error is the average Wasserstein-1 distance over parameters, in reference sds.",
        headline_table(summaries),
        "Error of perfect independent draws: " + ", ".join(f"{n:,} draws {e:.3f}" for n, e in perfect.items()),
        "Does the method know it failed? Fits that gave an answer:",
        alarm_table(rows),
        "Seeds badly off, out of 10, with the parameter most often worst:",
        trouble_table(summaries),
        "Typical seconds, full NUTS: median " + format_seconds(float(np.median([s.typical_seconds for s in summaries if s.strategy_name == "full"]))),
    ])  # fmt: skip
    (PROJECT / "results" / "tables.md").write_text(tables + "\n")
    draw_error_figure(summaries, PROJECT / "results" / "errors.png")
    print(tables)


if __name__ == "__main__":
    main()
