import numpy as np
import pytest

from posterior_approximations.benchmark import plan_tasks
from posterior_approximations.convergence import split_r_hat
from posterior_approximations.contracts import FitTask, GradingPolicy
from posterior_approximations.grading import grade_parameters, is_badly_off, sample_reference
from posterior_approximations.importance import pareto_smooth
from posterior_approximations.strategies import STRATEGIES, extract_draws


@pytest.fixture
def reference():
    rng = np.random.default_rng(1)
    return {"mu": rng.normal(3, 2, 10_000), "tau": rng.gamma(4, 1, 10_000)}


def test_reference_against_itself_is_perfect(reference):
    grades = grade_parameters(reference, reference)
    assert np.allclose(grades.wasserstein, 0) and np.allclose(grades.spread_ratio, 1)
    assert not is_badly_off(grades, GradingPolicy())


def test_error_is_in_reference_sds(reference):
    shifted = {**reference, "mu": reference["mu"] + reference["mu"].std() / 2}
    assert grade_parameters(shifted, reference).wasserstein[0] == pytest.approx(0.5)


@pytest.mark.parametrize("change", [lambda v: v + 1.1 * v.std(), lambda v: v.mean() + 0.45 * (v - v.mean()), lambda v: v.mean() + 2.2 * (v - v.mean())])
def test_one_bad_parameter_is_enough(reference, change):
    grades = grade_parameters({**reference, "tau": change(reference["tau"])}, reference)
    assert is_badly_off(grades, GradingPolicy())


def test_sample_reference_keeps_parameters_together(reference):
    paired = {"a": np.arange(1000.0), "b": np.arange(1000.0) * 2}
    sample = sample_reference(paired, 50, np.random.default_rng(0))
    assert len(sample["a"]) == 50 and np.allclose(sample["b"], 2 * sample["a"])


def test_pareto_smoothing_recovers_a_shifted_mean():
    rng = np.random.default_rng(0)
    proposal = rng.normal(0, 1.5, 20_000)                       # target is N(0.5, 1)
    log_ratios = -((proposal - 0.5) ** 2) / 2 + proposal**2 / (2 * 1.5**2)
    importance = pareto_smooth(log_ratios)
    assert importance.weights.sum() == pytest.approx(1) and importance.pareto_k < 0.7
    assert (importance.weights * proposal).sum() == pytest.approx(0.5, abs=0.05)


def test_pareto_k_flags_a_proposal_that_is_too_narrow():
    proposal = np.random.default_rng(0).normal(0, 0.3, 4000)    # target is N(0, 1)
    assert pareto_smooth(-(proposal**2) / 2 + proposal**2 / (2 * 0.3**2)).pareto_k > 0.7


def test_r_hat_sees_chains_that_disagree_or_drift():
    agreeing = np.random.default_rng(0).normal(size=(2, 1000))
    assert split_r_hat(agreeing) < 1.01
    assert split_r_hat(agreeing + np.array([[0], [2]])) > 1.2
    assert split_r_hat(agreeing + np.linspace(0, 4, 1000)) > 1.2


def test_extract_draws_reads_stan_indices():
    class FakeFit:
        def stan_variable(self, name):
            return {"mu": np.arange(4.0), "x": np.arange(24.0).reshape(4, 2, 3)}[name]

    draws = extract_draws(FakeFit(), ["mu", "x[2,3]"])
    assert draws["mu"].tolist() == [0, 1, 2, 3] and draws["x[2,3]"].tolist() == [5, 11, 17, 23]


def test_plan_skips_finished_work():
    finished = {FitTask("a", "full", 1)}
    tasks = plan_tasks(["a", "b"], 2, finished)
    assert len(tasks) == 2 * 2 * len(STRATEGIES) - 1 and not finished & set(tasks)
