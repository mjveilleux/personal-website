"""Runs every strategy on every posterior and appends to results/fits.csv. Resumes if stopped."""

import argparse
import csv
import multiprocessing
import os
from collections.abc import Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, fields
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from posterior_approximations import posteriordb
from posterior_approximations.contracts import BenchmarkRow, FitResult, FitTask, GradingPolicy, ParameterGrades
from posterior_approximations.grading import grade_parameters, is_badly_off
from posterior_approximations.strategies import STRATEGIES

PROJECT = Path(__file__).resolve().parents[2]
RESULTS = PROJECT / "results" / "fits.csv"
TIME_LIMIT_SECONDS = 600


def plan_tasks(
    posterior_names: Sequence[str], seed_count: int, finished: set[FitTask], strategy_names: Sequence[str] = tuple(STRATEGIES)
) -> list[FitTask]:
    """Every posterior x strategy x seed that is not done yet, one full seed at a time."""
    every_task = (
        FitTask(posterior_name, strategy_name, seed)
        for seed in range(1, seed_count + 1)
        for posterior_name in posterior_names
        for strategy_name in strategy_names
    )
    return [task for task in every_task if task not in finished]


def summarise(task: FitTask, result: FitResult, grades: ParameterGrades, policy: GradingPolicy) -> BenchmarkRow:
    return BenchmarkRow(
        **asdict(task),
        is_badly_off=is_badly_off(grades, policy),
        seconds=result.seconds,
        parameter_count=len(grades.parameter_names),
        average_wasserstein=float(grades.wasserstein.mean()),
        worst_wasserstein=float(grades.wasserstein.max()),
        worst_parameter=grades.parameter_names[int(grades.wasserstein.argmax())],
        worst_mean_error=float(grades.mean_error.max()),
        narrowest_spread_ratio=float(grades.spread_ratio.min()),
        widest_spread_ratio=float(grades.spread_ratio.max()),
        **result.diagnostics,
    )


def failed_row(task: FitTask, error: str) -> BenchmarkRow:
    """A strategy that returns nothing is graded as badly off, not dropped."""
    return BenchmarkRow(**asdict(task), is_badly_off=True, error=error[:200])


def run_task(task: FitTask, database: Path, policy: GradingPolicy) -> BenchmarkRow:
    try:
        reference = posteriordb.read_reference(database, task.posterior_name)
        model = posteriordb.load_model(database, task.posterior_name)
        result = STRATEGIES[task.strategy_name].fit(model, task.seed, list(reference))
        return summarise(task, result, grade_parameters(result.draws, reference), policy)
    except Exception as error:
        return failed_row(task, repr(error))


def run_isolated(task: FitTask, database: Path, policy: GradingPolicy) -> BenchmarkRow:
    """One fit per process, so a crash or a runaway fit costs one row."""
    context = multiprocessing.get_context("fork")
    receiver, sender = context.Pipe(duplex=False)
    process = context.Process(target=lambda: sender.send(run_task(task, database, policy)))
    process.start()
    sender.close()
    has_answer = receiver.poll(TIME_LIMIT_SECONDS)
    try:
        return receiver.recv() if has_answer else failed_row(task, f"over {TIME_LIMIT_SECONDS} seconds")
    except EOFError:
        return failed_row(task, "the process crashed")
    finally:
        process.kill() if not has_answer else None
        process.join()


def read_finished(results: Path) -> set[FitTask]:
    if not results.exists():
        return set()
    with results.open() as file:
        return {FitTask(r["posterior_name"], r["strategy_name"], int(r["seed"])) for r in csv.DictReader(file)}


def run_all(tasks: Sequence[FitTask], database: Path, policy: GradingPolicy, workers: int) -> Iterator[BenchmarkRow]:
    with ThreadPoolExecutor(workers) as pool:
        for future in as_completed([pool.submit(run_isolated, task, database, policy) for task in tasks]):
            yield future.result()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", default="", help="keep posteriors whose name contains this")
    parser.add_argument("--strategies", nargs="+", default=list(STRATEGIES), choices=list(STRATEGIES))
    parser.add_argument("--seeds", type=int, default=10)
    parser.add_argument("--workers", type=int, default=os.cpu_count(), help="fits at once, one core each")
    parser.add_argument("--results", type=Path, default=RESULTS)
    arguments = parser.parse_args()

    database = posteriordb.fetch(PROJECT / "posteriordb")
    posterior_names = [n for n in posteriordb.list_posteriors_with_reference(database) if arguments.only in n]
    tasks = plan_tasks(posterior_names, arguments.seeds, read_finished(arguments.results), arguments.strategies)
    print(f"{len(posterior_names)} posteriors, {len(tasks)} fits to run", flush=True)

    arguments.results.parent.mkdir(parents=True, exist_ok=True)
    is_new_file = not arguments.results.exists()
    with arguments.results.open("a", newline="") as file:
        writer = csv.DictWriter(file, [f.name for f in fields(BenchmarkRow)])
        if is_new_file:
            writer.writeheader()
        for count, row in enumerate(run_all(tasks, database, GradingPolicy(), arguments.workers), start=1):
            writer.writerow({k: f"{v:.5g}" if isinstance(v, float) else v for k, v in asdict(row).items()})
            file.flush()
            if count % 100 == 0 or row.error:
                print(count, row.posterior_name, row.strategy_name, row.seed, row.error or "", flush=True)


if __name__ == "__main__":
    main()
