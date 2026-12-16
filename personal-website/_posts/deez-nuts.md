---
title: "Deez NUTS: How Short Can a NUTS Run Be?"
date: 2026-12-15
tags: [stan, bayes, nuts, pathfinder, benchmarks]
excerpt: 2,850 fits across 57 posteriordb models to find out how little sampling you can get away with.
summary: 2,850 fits across 57 posteriordb models to find out how little sampling you can get away with.
---

The default NUTS run in Stan is 4 chains, 1,000 warm-up iterations and 1,000 draws. When I'm trying out model after model, most of that time goes into models I'm about to throw away. So how small can you go?

I compared five ways to fit the same Stan model:

| Method | Settings |
| --- | --- |
| Full NUTS | 4 chains, 1,000 warm-up + 1,000 draws |
| Short NUTS | 2 chains, 100 + 100 |
| Tiny NUTS | 2 chains, 50 + 50 |
| Pathfinder | 4 paths, 1,000 draws kept |
| Variational | mean-field ADVI, 1,000 draws |

The short version: 100 + 100 is usually about as good as 200 draws can be, **if you scale your predictors and check R-hat**. If you don't, it can be a disaster.

## The Setup

[posteriordb](https://github.com/stan-dev/posteriordb) is a collection of Stan models and data. For 57 of them it also ships 10,000 reference draws from very long runs, so there is an answer key. I ran every method on all 57 with 10 seeds each. That's 2,850 fits.

Each fit gets an error: how far its draws are from the reference draws (Wasserstein distance), in posterior standard deviations, averaged over the parameters. An error of 0.1 means the posterior is off by about a tenth of its own width.

A fit is **badly off** if any parameter's mean is more than 1 standard deviation away, or its spread is off by more than 2x, or the method gives no answer at all. I set those rules before running the full benchmark.

## The Results

![Error of each method across 57 posteriordb models](/assets/blog/deez-nuts-errors.png)

| Method | Error | Speedup | Badly off |
| --- | --- | --- | --- |
| Full NUTS | 0.03 | 1x | 1.8% |
| Short NUTS | 0.13 | 8x | 17.2% |
| Tiny NUTS | 0.19 | 17x | 32.8% |
| Pathfinder | 0.06 | 13x | 11.4% |
| Variational | 0.82 | 15x | 82.3% |

Error and speedup are for the typical (median) model. Badly off is the share of all 570 fits per method.

For scale: 100 perfect, independent draws from the true posterior would score 0.12, and 200 would score 0.09. So on a typical model, Short NUTS at 0.13 is close to as good as that few draws can get. The trouble is the red diamonds on the right.

Pathfinder surprised me. On a typical model it is twice as accurate as Short NUTS, and faster. But most of posteriordb is small regressions with a few parameters, which is the kind of problem Pathfinder is good at. Hold that thought.

Mean-field variational was badly off on most fits. It ignores correlations between parameters, so it comes out too narrow. It's fast, though!

## Scale Your Predictors

Why do short runs blow up? It's the warm-up. NUTS has to find the posterior and learn its shape before the draws are worth anything, and 100 iterations isn't always enough.

To check, I took 15 of the 16 models where Short NUTS went wrong and gave them 1,000 warm-up iterations but kept the same 100 draws per chain. Bad fits went from 95 to 11, and 8 of those 11 are a single model. (I skipped the 16th, `diamonds`, because it's slow.) So 200 draws is plenty for a decent picture. Getting to the right place is the hard part.

The usual culprit is parameters on wildly different scales.

posteriordb has a nice natural experiment for this. These two models are the same regression of log earnings on height, sex and their interaction. The only difference is that one standardizes height first:

| Badly off, out of 10 seeds | Full NUTS | Short NUTS | Tiny NUTS |
| --- | --- | --- | --- |
| Raw height | 0 | 5 | 10 |
| Standardized height | 0 | 0 | 2 |

Same data, same model, one line of `transformed data`.

## Would You Know?

This is the part that matters in practice, because you don't get an answer key at work. Each method comes with its own smoke alarm: R-hat over 1.1 for NUTS, and Pareto k over 0.7 for Pathfinder. Did the alarm go off when the fit was bad?

| Method | Bad fits caught | Bad fits missed |
| --- | --- | --- |
| Full NUTS | 4 of 9 | 5 |
| Short NUTS | 90 of 97 | 7 |
| Tiny NUTS | 176 of 186 | 10 |
| Pathfinder | 46 of 53 | 7 |

(These only count fits that gave an answer.)

For Short NUTS, R-hat caught nearly all of the bad fits, and all 7 that slipped through came from that same stubborn model (`one_comp_mm_elim_abs`, a drug concentration model). So a cheap run that fails R-hat tells you to run it longer, and a cheap run that passes is usually fine.

With chains this short, R-hat is noisy and gives plenty of false alarms. That's an okay trade when the fix is to run it again for longer.

## Two Posteriors Up Close

Gray is Full NUTS and blue is the cheaper method. First, eight schools:

![Eight schools posteriors by method](/assets/blog/deez-nuts-eight-schools.png)

Now remember Pathfinder doing so well? Here is a bigger hierarchical model: radon levels in 919 Minnesota homes, with intercepts and floor effects that vary across 85 counties. That's 176 parameters. The data is in posteriordb, but the model is mine and isn't one of the 57.

![Radon posteriors by method](/assets/blog/deez-nuts-radon.png)

Tiny NUTS gets close to the right answer in 0.36 seconds instead of 2. Pathfinder says the counties barely differ at all, and it's very confident about it. Its Pareto k was 3.0, so the alarm did go off.

## What I'd Do

- Standardize the predictors. It's free.
- While comparing models, start with 2 chains of 100 + 100. Check R-hat. If it's over 1.1, run longer.
- Pathfinder is great for small regressions. Don't trust it when Pareto k is over 0.7, and be careful with hierarchical models.
- Run Full NUTS on the model you actually keep. 200 draws is not enough for the tails or for anything you'd report.

## Caveats

- posteriordb leans toward small models. The biggest here has 66 graded parameters. One hierarchical example is a demonstration, not a benchmark.
- Everything ran at default settings. Pathfinder and ADVI could do better with tuning.
- Times are sampling only, on one core with chains run one after another. They don't include model setup or Stan's compile time.
- Full NUTS was badly off 10 times too. ARMA and an HMM had chains get stuck, one Lotka-Volterra run failed, and the drug model's reference has spreads that 4,000 draws didn't always reproduce.

## Code

The full code, the results of all 2,850 fits and the figures are [on GitHub](https://github.com/mjveilleux/personal-website/tree/main/blogs/Python/2026-12-15-deez-nuts). It uses [uv](https://docs.astral.sh/uv/) and [stanli](https://github.com/seantalts/stanli), which runs Stan models without a C++ toolchain:

```bash
git clone https://github.com/mjveilleux/personal-website
cd personal-website/blogs/Python/2026-12-15-deez-nuts

# quick check
uv run deez-nuts --only eight_schools --seeds 2 --results check.csv

# everything, about an hour on 2 cores
uv run deez-nuts --results my_fits.csv
```

Every method is a strategy: a frozen dataclass of settings with one `fit` method. They all return the same thing.

```python
@dataclass(frozen=True)
class FitResult:
    """What every strategy returns, whatever it did to get there."""

    draws: ParameterDraws
    seconds: float                    # the fitting call only
    diagnostics: Mapping[str, float] = field(default_factory=dict)


class FittingStrategy(Protocol):
    @property
    def label(self) -> str: ...

    @property
    def settings(self) -> str: ...

    def fit(self, model: Any, seed: int, parameter_names: Iterable[str]) -> FitResult: ...
```

Full, Short and Tiny NUTS are the same class with different numbers:

```python
STRATEGIES: Mapping[str, FittingStrategy] = {
    "full": NutsStrategy("Full NUTS", chains=4, warmup=1000, draws_per_chain=1000),
    "short": NutsStrategy("Short NUTS", chains=2, warmup=100, draws_per_chain=100),
    "tiny": NutsStrategy("Tiny NUTS", chains=2, warmup=50, draws_per_chain=50),
    "pathfinder": PathfinderStrategy(),
    "variational": VariationalStrategy(),
}
```

Grading is a pure function, draws in and grades out:

```python
def grade_parameters(draws: ParameterDraws, reference: ParameterDraws) -> ParameterGrades:
    """Compare every parameter's draws with the reference, in reference sds."""
    names = tuple(reference)
    reference_sd = np.array([reference[name].std() for name in names])
    reference_mean = np.array([reference[name].mean() for name in names])
    return ParameterGrades(
        parameter_names=names,
        wasserstein=np.array([wasserstein_distance(draws[n], reference[n]) for n in names]) / reference_sd,
        mean_error=np.abs(np.array([draws[n].mean() for n in names]) - reference_mean) / reference_sd,
        spread_ratio=np.array([draws[n].std() for n in names]) / reference_sd,
    )
```

And the radon model:

```stan
data {
  int<lower=0> N;
  int<lower=0> J;
  array[N] int<lower=1, upper=J> county_idx;
  vector[N] log_uppm;
  vector[N] floor_measure;
  vector[N] log_radon;
}
parameters {
  real mu;
  vector[2] beta;
  real<lower=0> sd_a;
  real<lower=0> sd_b;
  real<lower=0> sigma;
  vector[J] za;
  vector[J] zb;
}
transformed parameters {
  vector[J] a = sd_a * za;
  vector[J] b = sd_b * zb;
}
model {
  mu ~ normal(0, 5);
  beta ~ normal(0, 2);
  sd_a ~ normal(0, 1);
  sd_b ~ normal(0, 1);
  sigma ~ normal(0, 1);
  za ~ std_normal();
  zb ~ std_normal();
  log_radon ~ normal(mu + beta[1] * floor_measure + beta[2] * log_uppm
                     + a[county_idx] + b[county_idx] .* floor_measure, sigma);
}
```

To try your own sampler, write a class with a `fit` method and add one line to `STRATEGIES`. If you beat Deez NUTS, I want to hear about it.
