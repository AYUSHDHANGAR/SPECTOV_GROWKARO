from __future__ import annotations

import math
from typing import Any


class OnlineUCBPolicy:
    """Reproducible UCB1 policy for online continuous or binary reward streams."""

    def __init__(self, exploration_coeff: float = 1.5) -> None:
        self.exploration_coeff = exploration_coeff

    def initial_state(self) -> dict[str, Any]:
        return {
            "kind": "ucb1",
            "observations": 0,
            "cumulative_reward": 0.0,
            "mean_estimate": 0.0,
            "exploration_coeff": self.exploration_coeff,
        }

    def score_arms(
        self,
        states_by_route: dict[str, dict[str, Any]],
        total_observations: int,
    ) -> dict[str, dict[str, float]]:
        t = max(1, total_observations + 1)
        scores: dict[str, dict[str, float]] = {}
        for route_id, state in states_by_route.items():
            n_i = int(state.get("observations", 0))
            cum_r = float(state.get("cumulative_reward", 0.0))
            if n_i == 0:
                scores[route_id] = {
                    "score": 1e6,  # Cold-start arm exploration priority
                    "mean_estimate": 0.0,
                    "ucb_bonus": 1e6,
                    "observations": 0.0,
                }
            else:
                mean = cum_r / n_i
                bonus = math.sqrt((self.exploration_coeff * math.log(t)) / n_i)
                scores[route_id] = {
                    "score": mean + bonus,
                    "mean_estimate": mean,
                    "ucb_bonus": bonus,
                    "observations": float(n_i),
                }
        return scores

    def update_arm(self, state: dict[str, Any] | None, reward: float) -> dict[str, Any]:
        current = dict(state or self.initial_state())
        n_i = int(current.get("observations", 0)) + 1
        cum_r = float(current.get("cumulative_reward", 0.0)) + float(reward)
        current.update(
            {
                "kind": "ucb1",
                "observations": n_i,
                "cumulative_reward": cum_r,
                "mean_estimate": cum_r / n_i,
                "exploration_coeff": self.exploration_coeff,
            }
        )
        return current
