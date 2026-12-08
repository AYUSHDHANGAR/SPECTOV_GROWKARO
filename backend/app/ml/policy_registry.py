from __future__ import annotations

from typing import Any

from app.ml.contextual_bandit import ContextualThompsonSamplingPolicy, LinUCBPolicy
from app.ml.thompson_sampling import OnlineThompsonSamplingPolicy
from app.ml.ucb import OnlineUCBPolicy

SUPPORTED_ONLINE_ALGORITHMS = {
    "thompson_sampling",
    "contextual_thompson_sampling",
    "ucb",
    "linucb",
    "epsilon_greedy",
    "softmax",
    "random_baseline",
    "fixed_route",
}


class OnlinePolicyRegistry:
    """Dispatches online selection & update calls across persisted bandit states."""

    def __init__(self, algorithm: str, parameters: dict[str, Any] | None = None) -> None:
        self.algorithm = algorithm.lower().replace("-", "_")
        self.parameters = parameters or {}
        seed = self.parameters.get("random_state")

        if self.algorithm == "contextual_thompson_sampling":
            self._impl = ContextualThompsonSamplingPolicy(
                v=float(self.parameters.get("v", 0.35)),
                l2_reg=float(self.parameters.get("l2_reg", 1.0)),
                seed=seed,
            )
            self.is_contextual = True
        elif self.algorithm == "linucb":
            self._impl = LinUCBPolicy(
                alpha=float(self.parameters.get("alpha", 0.85)),
                l2_reg=float(self.parameters.get("l2_reg", 1.0)),
            )
            self.is_contextual = True
        elif self.algorithm == "ucb":
            self._impl = OnlineUCBPolicy(
                exploration_coeff=float(self.parameters.get("exploration_coeff", 1.5))
            )
            self.is_contextual = False
        elif self.algorithm == "thompson_sampling":
            reward_type = str(self.parameters.get("reward_type", "continuous"))
            self._impl = OnlineThompsonSamplingPolicy(reward_type=reward_type, seed=seed)
            self.is_contextual = False
        else:
            # Fallback to Gaussian TS or UCB/simple counter for non-contextual baselines
            self._impl = OnlineThompsonSamplingPolicy(reward_type="continuous", seed=seed)
            self.is_contextual = False

    def initial_state(self) -> dict[str, Any]:
        return self._impl.initial_state()

    def score_routes(
        self,
        states_by_route: dict[str, dict[str, Any]],
        context: dict[str, Any] | None,
        total_observations: int,
    ) -> dict[str, dict[str, float]]:
        if isinstance(self._impl, (ContextualThompsonSamplingPolicy, LinUCBPolicy)):
            return self._impl.score_arms(states_by_route, context)
        if isinstance(self._impl, OnlineUCBPolicy):
            return self._impl.score_arms(states_by_route, total_observations)
        return self._impl.score_arms(states_by_route)

    def update_route(
        self,
        state: dict[str, Any] | None,
        context: dict[str, Any] | None,
        reward: float,
    ) -> dict[str, Any]:
        if isinstance(self._impl, (ContextualThompsonSamplingPolicy, LinUCBPolicy)):
            return self._impl.update_arm(state, context, reward)
        return self._impl.update_arm(state, reward)
