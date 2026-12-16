# Comparing Posterior Approximations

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

    uv run benchmark            # fetches posteriordb, then fits; resumes if stopped
    uv run make-figures   # the eight schools and radon figures
    uv run make-report     # after benchmark: tables and summary figures from results/fits.csv
    uv run check-warmup     # is it the warm-up?
    uv run check-reference recipe   # is the yardstick fair?
    uv run pytest

`uv run benchmark --only eight_schools --seeds 2 --results /tmp/check.csv` is a quick check.

The raw fits are not in the repo. `benchmark` writes them to `results/fits.csv`;
`results/tables.md` has the summary.

## How the code is laid out

Frozen dataclasses go between steps, the steps are pure functions where they can
be, and each fitting method is a strategy with the same `fit` method.

| File | What it holds |
| --- | --- |
| `contracts.py` | The dataclasses every step takes in and gives out |
| `strategies.py` | The five strategies, and `STRATEGIES`, the one list of them |
| `grading.py`, `importance.py`, `convergence.py` | Pure functions: arrays in, arrays out |
| `posteriordb.py` | All downloading and file reading |
| `benchmark.py` | Plans the fits, runs each in its own process, writes the rows |
| `report.py`, `examples.py`, `warmup_check.py`, `reference_check.py` | Tables, figures and follow-up checks |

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

## Added after the first full run

R-hat was added once the results showed how often short runs go wrong. The NUTS
fits were rerun with the same seeds, and every other column came out identical.
The 1.1 cutoff is the old rule of thumb, not tuned here. `warmup_check.py` came
afterwards too.

## Is the yardstick fair?

posteriordb made its reference draws with Stan's NUTS: 10 chains, at least 10,000
warm-up iterations, every 10th draw kept, 10,000 draws in all. Most models used
Stan's default adapt_delta of 0.8; a few used more. Full NUTS here is Stan's
defaults: 4 chains, 1,000 + 1,000, adapt_delta 0.8, tree depth 10, diagonal metric.

`reference_check.py` tests two things:

- **posteriordb's own recipe, run through stanli.** On the 41 models quick enough
  to try, the typical error is 0.017. Two sets of 10,000 perfect draws from a
  normal distribution differ by 0.017 as well.
- **Official Stan (PyStan 3) at the Full NUTS settings.** On 55 of 57 models, 3
  seeds each, the typical error is 0.028. stanli scores 0.028 on the same models.
  `diamonds` and `mcycle_gp` were stopped for time.

Full NUTS never scores 0: 4,000 perfect draws would score about 0.023 against
10,000 reference draws, and NUTS draws are not quite independent. The one model
where every version can go wrong is `arma11`, where a chain sometimes gets stuck.

The figures use Work Sans when it is installed.
