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

    pip install -r requirements.txt
    python bench.py     # fetches posteriordb, then fits; resumes if stopped
    python report.py    # tables and figures from results/fits.csv

`python bench.py --only eight_schools --seeds 2` is a quick check.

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
