from __future__ import annotations

import math
from typing import Any

import numpy as np

FEATURE_NAMES = [
    "bias",
    "query_length_norm",
    "complexity_estimate",
    "requires_retrieval",
    "requires_tool",
    "reasoning_difficulty",
    "latency_urgency",
    "budget_headroom",
    "domain_fit",
    "availability_ratio",
]
FEATURE_DIM = len(FEATURE_NAMES)

_DOMAIN_INDEX = {
    "general": 0.25,
    "qa": 0.40,
    "knowledge": 0.55,
    "coding": 0.70,
    "math": 0.85,
    "analysis": 0.80,
    "advertising": 0.60,
    "ecommerce": 0.50,
    "finance": 0.90,
}


def extract_context_features(context: dict[str, Any] | None) -> np.ndarray:
    """Convert request or ad impression context into a normalized 10-D feature vector."""
    ctx = context or {}
    query_len = float(ctx.get("query_length", len(str(ctx.get("prompt_preview", ""))) or 120))
    query_length_norm = min(1.0, max(0.0, query_len / 2000.0))

    complexity = min(1.0, max(0.0, float(ctx.get("complexity_estimate", 0.5))))
    requires_retrieval = 1.0 if ctx.get("requires_retrieval", False) else 0.0
    requires_tool = 1.0 if ctx.get("requires_tool", False) else 0.0
    reasoning_diff = min(1.0, max(0.0, float(ctx.get("reasoning_difficulty", complexity))))

    latency_limit = float(ctx.get("latency_constraint_ms", 2500.0))
    latency_urgency = min(1.0, max(0.0, 1.0 - min(latency_limit, 5000.0) / 5000.0))

    budget_headroom = min(1.0, max(0.0, float(ctx.get("available_budget_ratio", 1.0))))
    domain_key = str(ctx.get("domain", ctx.get("category", "general"))).strip().lower()
    domain_fit = _DOMAIN_INDEX.get(domain_key, 0.5)
    availability_ratio = min(1.0, max(0.0, float(ctx.get("route_availability_ratio", 1.0))))

    vec = np.array(
        [
            1.0,
            query_length_norm,
            complexity,
            requires_retrieval,
            requires_tool,
            reasoning_diff,
            latency_urgency,
            budget_headroom,
            domain_fit,
            availability_ratio,
        ],
        dtype=float,
    )
    # L2-normalize non-bias features for numerical stability
    norm = float(np.linalg.norm(vec[1:]))
    if norm > 1e-8:
        vec[1:] = vec[1:] / max(norm, 1.0)
    return vec


class LinUCBPolicy:
    """Disjoint LinUCB contextual bandit with persistent ridge state per route."""

    def __init__(self, alpha: float = 0.85, l2_reg: float = 1.0, dim: int = FEATURE_DIM) -> None:
        self.alpha = alpha
        self.l2_reg = l2_reg
        self.dim = dim

    def initial_state(self) -> dict[str, Any]:
        return {
            "kind": "linucb",
            "dim": self.dim,
            "alpha": self.alpha,
            "l2_reg": self.l2_reg,
            "A": (np.eye(self.dim) * self.l2_reg).tolist(),
            "b": np.zeros(self.dim).tolist(),
            "observations": 0,
            "cumulative_reward": 0.0,
            "mean_estimate": 0.0,
        }

    def score_arms(
        self,
        states_by_route: dict[str, dict[str, Any]],
        context: dict[str, Any] | None,
    ) -> dict[str, dict[str, float]]:
        x = extract_context_features(context)
        scores: dict[str, dict[str, float]] = {}
        for route_id, state in states_by_route.items():
            A = np.array(state.get("A") or (np.eye(self.dim) * self.l2_reg), dtype=float)
            b = np.array(state.get("b") or np.zeros(self.dim), dtype=float)
            # Ensure SPD stability
            A_reg = A + np.eye(self.dim) * 1e-6
            theta = np.linalg.solve(A_reg, b)
            A_inv_x = np.linalg.solve(A_reg, x)
            expected = float(theta @ x)
            uncertainty = math.sqrt(max(0.0, float(x @ A_inv_x)))
            ucb = expected + self.alpha * uncertainty
            scores[route_id] = {
                "score": ucb,
                "mean_estimate": expected,
                "ucb_bonus": self.alpha * uncertainty,
                "observations": float(state.get("observations", 0)),
            }
        return scores

    def update_arm(
        self,
        state: dict[str, Any] | None,
        context: dict[str, Any] | None,
        reward: float,
    ) -> dict[str, Any]:
        current = dict(state or self.initial_state())
        x = extract_context_features(context)
        A = np.array(current.get("A") or (np.eye(self.dim) * self.l2_reg), dtype=float)
        b = np.array(current.get("b") or np.zeros(self.dim), dtype=float)
        A = A + np.outer(x, x)
        b = b + float(reward) * x
        n_obs = int(current.get("observations", 0)) + 1
        cum_r = float(current.get("cumulative_reward", 0.0)) + float(reward)
        current.update(
            {
                "kind": "linucb",
                "dim": self.dim,
                "alpha": self.alpha,
                "l2_reg": self.l2_reg,
                "A": A.tolist(),
                "b": b.tolist(),
                "observations": n_obs,
                "cumulative_reward": cum_r,
                "mean_estimate": cum_r / n_obs,
            }
        )
        return current


class ContextualThompsonSamplingPolicy:
    """Linear Gaussian Contextual Thompson Sampling with persistent precision matrix B."""

    def __init__(
        self,
        v: float = 0.35,
        l2_reg: float = 1.0,
        dim: int = FEATURE_DIM,
        seed: int | None = None,
    ) -> None:
        self.v = v
        self.l2_reg = l2_reg
        self.dim = dim
        self.rng = np.random.default_rng(seed)

    def initial_state(self) -> dict[str, Any]:
        return {
            "kind": "contextual_thompson_sampling",
            "dim": self.dim,
            "v": self.v,
            "l2_reg": self.l2_reg,
            "B": (np.eye(self.dim) * self.l2_reg).tolist(),
            "f": np.zeros(self.dim).tolist(),
            "observations": 0,
            "cumulative_reward": 0.0,
            "mean_estimate": 0.0,
        }

    def score_arms(
        self,
        states_by_route: dict[str, dict[str, Any]],
        context: dict[str, Any] | None,
    ) -> dict[str, dict[str, float]]:
        x = extract_context_features(context)
        scores: dict[str, dict[str, float]] = {}
        for route_id, state in states_by_route.items():
            B = np.array(state.get("B") or (np.eye(self.dim) * self.l2_reg), dtype=float)
            f = np.array(state.get("f") or np.zeros(self.dim), dtype=float)
            B_reg = B + np.eye(self.dim) * 1e-6
            mu = np.linalg.solve(B_reg, f)
            cov = (self.v ** 2) * np.linalg.inv(B_reg)
            cov = 0.5 * (cov + cov.T) + np.eye(self.dim) * 1e-7
            theta_tilde = self.rng.multivariate_normal(mean=mu, cov=cov)
            sampled_score = float(theta_tilde @ x)
            mean_est = float(mu @ x)
            scores[route_id] = {
                "score": sampled_score,
                "mean_estimate": mean_est,
                "observations": float(state.get("observations", 0)),
            }
        return scores

    def update_arm(
        self,
        state: dict[str, Any] | None,
        context: dict[str, Any] | None,
        reward: float,
    ) -> dict[str, Any]:
        current = dict(state or self.initial_state())
        x = extract_context_features(context)
        B = np.array(current.get("B") or (np.eye(self.dim) * self.l2_reg), dtype=float)
        f = np.array(current.get("f") or np.zeros(self.dim), dtype=float)
        B = B + np.outer(x, x)
        f = f + float(reward) * x
        n_obs = int(current.get("observations", 0)) + 1
        cum_r = float(current.get("cumulative_reward", 0.0)) + float(reward)
        current.update(
            {
                "kind": "contextual_thompson_sampling",
                "dim": self.dim,
                "v": self.v,
                "l2_reg": self.l2_reg,
                "B": B.tolist(),
                "f": f.tolist(),
                "observations": n_obs,
                "cumulative_reward": cum_r,
                "mean_estimate": cum_r / n_obs,
            }
        )
        return current
