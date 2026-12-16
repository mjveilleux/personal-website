# Deez NUTS: how short can a NUTS run be?

Code for the blog post of the same name. Five ways to fit a Stan model, graded
against the reference draws in [posteriordb](https://github.com/stan-dev/posteriordb).

| Variant | Settings |
| --- | --- |
| Full NUTS | 4 chains, 1,000 warm-up + 1,000 draws |
| Short NUTS | 2 chains, 100 + 100 |
| Tiny NUTS | 2 chains, 50 + 50 |
| Pathfinder | 4 paths of 1,000 draws, pooled, 1,000 kept by Pareto-smoothed importance resampling |
| Variational | Mean-field ADVI, 1,000 draws |

Everything runs the same Stan program on the same data, through
[stanli](https://github.com/seantalts/stanli). No C++ toolchain needed.

## Run it

With [uv](https://docs.astral.sh/uv/):

    uv run deez-nuts            # fetches posteriordb, then fits; resumes if stopped
    uv run deez-nuts-examples   # the eight schools and radon figures
    uv run deez-nuts-report     # tables and summary figures from results/fits.csv
    uv run pytest

`uv run deez-nuts --only eight_schools --seeds 2 --results /tmp/check.csv` is a quick check.

## How the code is laid out

Frozen dataclasses go between steps, the steps are pure functions where they can
be, and each fitting method is a strategy with the same `fit` method.

| File | What it holds |
| --- | --- |
| `contracts.py` | The dataclasses every step takes in and gives out |
| `strategies.py` | The five strategies, and `STRATEGIES`, the one list of them |
| `grading.py`, `importance.py` | Pure functions: arrays in, arrays out |
| `posteriordb.py` | All downloading and file reading |
| `benchmark.py` | Plans the fits, runs each in its own process, writes the rows |
| `report.py`, `examples.py` | Tables and figures |

To add a method, write a frozen dataclass with `label`, `settings` and `fit`, and
add it to `STRATEGIES`.

## How a fit is graded

Set before the benchmark was run:

- **Models:** every posterior in posteriordb that has reference draws. None dropped.
- **Seeds:** 10 per variant.
- **Error:** for each parameter, the Wasserstein-1 distance between the fit's
  draws and the 10,000 reference draws, in units of the reference standard
  deviation. A fit's score is the average over parameters.
- **Badly off:** any parameter whose mean is more than 1 reference standard
  deviation away, or whose spread is off by more than a factor of 2. A fit that
  errors or takes over 10 minutes also counts.
- **Floor:** 100 independent draws from the reference itself, scored the same way.
  No 100-draw method can be expected to beat it.
- **Time:** the sampling call only. Chains run one after another on one core.

posteriordb's models and data are downloaded, not copied here.
