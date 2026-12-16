"""Is the yardstick fair? Two checks of Full NUTS against posteriordb.

recipe   posteriordb's own settings for each model, run through stanli. If stanli
         samples the way the reference did, the error is what two sets of 10,000
         draws from the same posterior show by chance.
pystan   Full NUTS with the official Stan library instead of stanli, same settings.
         Needs a C++ compiler: uv run --with pystan --python 3.12 check-reference pystan

Both append to results/reference_check.csv."""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict, dataclass, fields
from pathlib import Path

import numpy as np

from posterior_approximations import posteriordb
from posterior_approximations.benchmark import PROJECT, RESULTS
from posterior_approximations.contracts import GradingPolicy, ParameterDraws
from posterior_approximations.grading import grade_parameters, is_badly_off
from posterior_approximations.strategies import extract_draws

DATABASE = PROJECT / "posteriordb" / "posterior_database"
OUTPUT = PROJECT / "results" / "reference_check.csv"
RECIPE_LIMIT_SECONDS = 4.0                           # skip models whose Full NUTS takes longer: the recipe is 25x the work


@dataclass(frozen=True)
class ReferenceCheckRow:
    posterior_name: str
    check: str
    seed: int
    average_wasserstein: float | None
    is_badly_off: bool | None
    error: str = ""


def grade_row(posterior_name: str, check: str, seed: int, draws: ParameterDraws, reference: ParameterDraws) -> ReferenceCheckRow:
    grades = grade_parameters(draws, reference)
    return ReferenceCheckRow(posterior_name, check, seed, round(float(grades.wasserstein.mean()), 5), is_badly_off(grades, GradingPolicy()))


def run_recipe(posterior_name: str) -> list[ReferenceCheckRow]:
    reference = posteriordb.read_reference(DATABASE, posterior_name)
    settings = posteriordb.read_reference_settings(DATABASE, posterior_name)
    control = settings.get("control", {})
    model = posteriordb.load_model(DATABASE, posterior_name)
    stan_fit = model.sample(
        seed=1, chains=settings["chains"], warmup=settings["warmup"], samples=settings["iter"] - settings["warmup"], thin=settings["thin"],
        delta=control.get("adapt_delta", 0.8), max_depth=control.get("max_treedepth", 10), parallel_chains=1, refresh=0, show_messages=False,
    )  # fmt: skip
    return [grade_row(posterior_name, "recipe", 1, extract_draws(stan_fit, list(reference)), reference)]


def run_pystan(posterior_name: str) -> list[ReferenceCheckRow]:
    import stan

    reference = posteriordb.read_reference(DATABASE, posterior_name)
    posterior = json.loads((DATABASE / "posteriors" / f"{posterior_name}.json").read_text())
    program = (DATABASE / "models" / "stan" / f"{posterior['model_name']}.stan").read_text()
    data = json.loads(posteriordb.unpack_data(DATABASE, posterior["data_name"]).read_text())
    rows = []
    for seed in (1, 2, 3):
        fit = stan.build(program, data=data, random_seed=seed).sample(num_chains=4, num_warmup=1000, num_samples=1000)
        columns = fit.to_frame()
        draws = {name: np.asarray(columns[name.replace("[", ".").replace(",", ".").rstrip("]")]) for name in reference}
        rows.append(grade_row(posterior_name, "pystan", seed, draws, reference))
    return rows


def run_safely(check: str, posterior_name: str) -> list[ReferenceCheckRow]:
    try:
        return {"recipe": run_recipe, "pystan": run_pystan}[check](posterior_name)
    except BaseException as error:
        return [ReferenceCheckRow(posterior_name, check, 1, None, None, repr(error)[:150])]


def choose_posteriors(check: str, results: Path) -> list[str]:
    with results.open() as file:
        full = [r for r in csv.DictReader(file) if r["strategy_name"] == "full" and r["seconds"]]
    typical_seconds = {name: np.median([float(r["seconds"]) for r in full if r["posterior_name"] == name]) for name in {r["posterior_name"] for r in full}}
    ordered = sorted(typical_seconds, key=typical_seconds.get)
    return [name for name in ordered if check == "pystan" or typical_seconds[name] < RECIPE_LIMIT_SECONDS]


def main() -> None:
    check = sys.argv[1]
    posterior_names = choose_posteriors(check, RESULTS)
    is_new_file = not OUTPUT.exists()
    with OUTPUT.open("a", newline="") as file, ProcessPoolExecutor(1) as pool:
        writer = csv.DictWriter(file, [f.name for f in fields(ReferenceCheckRow)])
        if is_new_file:
            writer.writeheader()
        for future in as_completed([pool.submit(run_safely, check, name) for name in posterior_names]):
            for row in future.result():
                writer.writerow(asdict(row))
                print(row, flush=True)
            file.flush()


if __name__ == "__main__":
    main()
