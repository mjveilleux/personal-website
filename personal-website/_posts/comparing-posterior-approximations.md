---
title: "Comparing Posterior Approximations"
date: 2026-12-16
tags: [stan, bayes, nuts, pathfinder, variational-inference]
---

A full NUTS run is the standard way to fit a Bayesian model in Stan, but it can be slow. I compared it with four faster options on 57 models from posteriordb[^1].

I want approximations for two reasons. The first is finding the right spec: I want to iterate on larger models, so a fit only has to be good enough to tell me which spec to keep. The second is the truest inference: once I have the spec, I want to get as close to the real posterior as I can. Those are different jobs, and they may need different methods.

## Results

![Error of each method on each of the 57 models](/assets/blog/approximation-errors.png)

| Method | Error | Speed | Bad |
| --- | --- | --- | --- |
| Full NUTS | 0.03 | 1x | 2% |
| Short NUTS | 0.13 | 8x | 17% |
| Tiny NUTS | 0.19 | 17x | 33% |
| Pathfinder | 0.06 | 13x | 11% |
| Variational | 0.82 | 15x | 82% |

- **Short NUTS** is usually close, and R-hat caught 90 of its 97 bad fits.
- **Pathfinder** did best of the fast ones on these mostly small models, but struggles with the hierarchical ones below.
- **Variational** is fast and usually wrong.

**Error** is the distance from posteriordb's reference draws, in posterior standard deviations. Nobody scores 0, because two sets of random draws never match exactly. Official Stan with the same settings as Full NUTS also scores 0.03.

**Bad** is the share of fits where a parameter's mean is more than 1 standard deviation away, its spread is off by more than 2x, or the method gave no answer.

## Method

Every method fit the same Stan models on the same data, with 10 seeds each.

- **Full NUTS**[^2]: Stan's defaults, 4 chains of 1,000 warm-up + 1,000 draws
- **Short NUTS**: 2 chains of 100 + 100
- **Tiny NUTS**: 2 chains of 50 + 50
- **Pathfinder**[^3]: 4 paths, 1,000 draws kept
- **Variational**[^4]: mean-field ADVI, 1,000 draws

The reference draws come from Stan's NUTS too, just run much longer: 10 chains, at least 10,000 warm-up iterations each, and 10,000 draws kept.

## Eight Schools

The classic small hierarchical model[^5], with 10 parameters. Each curve is a single run, scaled to the same height.

![Eight schools: each faster method drawn over Full NUTS](/assets/blog/eight-schools.png)

## Radon

Radon in 919 Minnesota homes across 85 counties[^6], with 176 parameters. This model is my own, so Full NUTS is the yardstick.

![Radon: each faster method drawn over Full NUTS](/assets/blog/radon.png)

<details>
<summary>Show the Stan code</summary>

```stan
data {
  int<lower=0> N;
  int<lower=0> J;
  array[N] int<lower=1, upper=J>
    county_idx;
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
  log_radon ~ normal(
    mu
    + beta[1] * floor_measure
    + beta[2] * log_uppm
    + a[county_idx]
    + b[county_idx] .* floor_measure,
    sigma
  );
}
```

</details>

## Takeaways

- **We just need little short NUTS.** For finding the right spec, 2 chains of 100 + 100 is usually enough, and it held up on the hierarchical models.
- **Check R-hat.** If it's over 1.1, run it longer.
- **Use Full NUTS for the final inference.**

The code is in the repo [here](https://github.com/mjveilleux/personal-website/tree/main/blogs/Python/2026-12-16-comparing-posterior-approximations).

[^1]: Magnusson et al. (2025). [posteriordb: Testing, Benchmarking and Developing Bayesian Inference Algorithms](https://proceedings.mlr.press/v258/magnusson25a.html). AISTATS.
[^2]: Hoffman and Gelman (2014). [The No-U-Turn Sampler](https://jmlr.org/papers/v15/hoffman14a.html). JMLR 15.
[^3]: Zhang et al. (2022). [Pathfinder: Parallel quasi-Newton variational inference](https://www.jmlr.org/papers/v23/21-0889.html). JMLR 23.
[^4]: Kucukelbir et al. (2017). [Automatic Differentiation Variational Inference](https://jmlr.org/papers/v18/16-107.html). JMLR 18.
[^5]: Rubin (1981). [Estimation in Parallel Randomized Experiments](https://doi.org/10.3102/10769986006004377). Journal of Educational Statistics 6(4).
[^6]: Gelman (2006). [Multilevel (Hierarchical) Modeling: What It Can and Cannot Do](https://doi.org/10.1198/004017005000000661). Technometrics 48(3).
