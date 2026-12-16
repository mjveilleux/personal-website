// Minnesota radon: county intercepts and county floor effects, non-centered.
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
