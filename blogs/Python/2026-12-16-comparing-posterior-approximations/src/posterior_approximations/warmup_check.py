"""Is it the warm-up? Refit the models where Short NUTS went wrong with a long warm-up and the same 100 draws."""

import csv
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from posterior_approximations import benchmark, posteriordb
from posterior_approximations.benchmark import PROJECT, RESULTS, run_isolated
from posterior_approximations.contracts import FitTask, GradingPolicy
from posterior_approximations.strategies import STRATEGIES, NutsStrategy

LONG_WARMUP = NutsStrategy("Short NUTS, long warm-up", chains=2, warmup=1000, draws_per_chain=100)
TOO_SLOW = {"diamonds-diamonds"}                     # minutes per fit; 3 of its 10 short runs were badly off
SEEDS = range(1, 11)


def main() -> None:
    benchmark.STRATEGIES = {**STRATEGIES, "long_warmup": LONG_WARMUP}
    with RESULTS.open() as file:
        short_rows = [r for r in csv.DictReader(file) if r["strategy_name"] == "short"]
    badly_off_before = Counter(r["posterior_name"] for r in short_rows if r["is_badly_off"] == "True" and r["posterior_name"] not in TOO_SLOW)

    database = posteriordb.fetch(PROJECT / "posteriordb")
    tasks = [FitTask(name, "long_warmup", seed) for name in sorted(badly_off_before) for seed in SEEDS]
    with ThreadPoolExecutor(2) as pool:
        rows = list(pool.map(lambda task: run_isolated(task, database, GradingPolicy()), tasks))
    badly_off_after = Counter(row.posterior_name for row in rows if row.is_badly_off)

    lines = ["| Model | 100 warm-up + 100 draws | 1,000 warm-up + 100 draws |", "| --- | --- | --- |"]
    lines += [f"| {name} | {badly_off_before[name]} | {badly_off_after[name]} |" for name in sorted(badly_off_before)]
    lines += [f"| Total, of {len(tasks)} | {badly_off_before.total()} | {badly_off_after.total()} |"]
    (PROJECT / "results" / "warmup_check.md").write_text("Seeds badly off, out of 10.\n\n" + "\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
