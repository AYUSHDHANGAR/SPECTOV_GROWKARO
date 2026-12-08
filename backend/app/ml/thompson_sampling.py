from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass
class BernoulliArmPosterior:
    """Beta-Bernoulli posterior for binary CTR / success observations."""

    alpha: float = 1.0
    beta: float = 1.0
    observations: int = 0
    cumulative_reward: float = 0.0

    def sample(self, rng: np.random.Generator) -> float:
        return float(rng.beta(max(self.alpha, 1e-3), max(self.beta, 1e-3)))

    def mean(self) -> float:
        return self.alpha / max(self.alpha + self.beta, 1e-9)

    def update(self, binary_reward: float) -> None:
        r = 1.0 if binary_reward >= 0.5 else 0.0
        self.alpha += r
        self.beta += 1.0 - r
        self.observations += 1
        self.cumulative_reward += r

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": "bernoulli",
            "alpha": self.alpha,
            "beta": self.beta,
            "observations": self.observations,
            "cumulative_reward": self.cumulative_reward,
            "mean_estimate": self.mean(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BernoulliArmPosterior":
        return cls(
            alpha=float(data.get("alpha", 1.0)),
            beta=float(data.get("beta", 1.0)),
            observations=int(data.get("observations", 0)),
            cumulative_reward=float(data.get("cumulative_reward", 0.0)),
        )


@dataclass
class GaussianArmPosterior:
    """Normal-Inverse-Gamma conjugate posterior for continuous multi-objective rewards."""

    mu_0: float = 0.0
    lambda_0: float = 1.0
    alpha_0: float = 2.0
    beta_0: float = 0.25
    observations: int = 0
    cumulative_reward: float = 0.0
    sum_sq_reward: float = 0.0

    def _posterior_params(self) -> tuple[float, float, float, float]:
        n = self.observations
        if n == 0:
            return self.mu_0, self.lambda_0, self.alpha_0, self.beta_0
        sample_mean = self.cumulative_reward / n
        sse = max(0.0, self.sum_sq_reward - n * (sample_mean ** 2))
        lambda_n = self.lambda_0 + n
        mu_n = (self.lambda_0 * self.mu_0 + self.cumulative_reward) / lambda_n
        alpha_n = self.alpha_0 + 0.5 * n
        beta_n = (
            self.beta_0
            + 0.5 * sse
            + (self.lambda_0 * n * ((sample_mean - self.mu_0) ** 2)) / (2.0 * lambda_n)
        )
        return mu_n, lambda_n, alpha_n, max(beta_n, 1e-6)

    def sample(self, rng: np.random.Generator) -> float:
        mu_n, lambda_n, alpha_n, beta_n = self._posterior_params()
        # Sample precision tau ~ Gamma(alpha_n, 1 / beta_n) -> variance = 1 / tau
        tau = float(rng.gamma(shape=alpha_n, scale=1.0 / beta_n))
        std = math.sqrt(1.0 / max(tau * lambda_n, 1e-9))
        return float(rng.normal(loc=mu_n, scale=std))

    def mean(self) -> float:
        mu_n, _, _, _ = self._posterior_params()
        return mu_n

    def uncertainty(self) -> float:
        _, lambda_n, alpha_n, beta_n = self._posterior_params()
        expected_var = beta_n / max(alpha_n - 1.0, 0.5)
        return math.sqrt(expected_var / max(lambda_n, 1e-6))

    def update(self, reward: float) -> None:
        r = float(reward)
        self.observations += 1
        self.cumulative_reward += r
        self.sum_sq_reward += r * r

    def to_dict(self) -> dict[str, Any]:
        mu_n, lambda_n, alpha_n, beta_n = self._posterior_params()
        return {
            "kind": "gaussian_nig",
            "mu_0": self.mu_0,
            "lambda_0": self.lambda_0,
            "alpha_0": self.alpha_0,
            "beta_0": self.beta_0,
            "observations": self.observations,
            "cumulative_reward": self.cumulative_reward,
            "sum_sq_reward": self.sum_sq_reward,
            "mean_estimate": mu_n,
            "uncertainty": self.uncertainty(),
            "posterior_lambda": lambda_n,
            "posterior_alpha": alpha_n,
            "posterior_beta": beta_n,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "GaussianArmPosterior":
        return cls(
            mu_0=float(data.get("mu_0", 0.0)),
            lambda_0=float(data.get("lambda_0", 1.0)),
            alpha_0=float(data.get("alpha_0", 2.0)),
            beta_0=float(data.get("beta_0", 0.25)),
            observations=int(data.get("observations", 0)),
            cumulative_reward=float(data.get("cumulative_reward", 0.0)),
            sum_sq_reward=float(data.get("sum_sq_reward", 0.0)),
        )


class OnlineThompsonSamplingPolicy:
    """Online Thompson Sampling supporting both Bernoulli and continuous Gaussian rewards."""

    def __init__(self, reward_type: str = "continuous", seed: int | None = None) -> None:
        self.reward_type = reward_type
        self.rng = np.random.default_rng(seed)

    def initial_state(self) -> dict[str, Any]:
        arm = BernoulliArmPosterior() if self.reward_type == "bernoulli" else GaussianArmPosterior()
        return arm.to_dict()

    def _load_arm(self, state: dict[str, Any] | None) -> BernoulliArmPosterior | GaussianArmPosterior:
        if not state:
            return BernoulliArmPosterior() if self.reward_type == "bernoulli" else GaussianArmPosterior()
        if state.get("kind") == "bernoulli" or self.reward_type == "bernoulli":
            return BernoulliArmPosterior.from_dict(state)
        return GaussianArmPosterior.from_dict(state)

    def score_arms(self, states_by_route: dict[str, dict[str, Any]]) -> dict[str, dict[str, float]]:
        scores: dict[str, dict[str, float]] = {}
        for route_id, state in states_by_route.items():
            arm = self._load_arm(state)
            sampled = arm.sample(self.rng)
            scores[route_id] = {
                "score": sampled,
                "mean_estimate": arm.mean(),
                "observations": float(arm.observations),
            }
        return scores

    def update_arm(self, state: dict[str, Any] | None, reward: float) -> dict[str, Any]:
        arm = self._load_arm(state)
        arm.update(reward)
        return arm.to_dict()
