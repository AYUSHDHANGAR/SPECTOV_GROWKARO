from __future__ import annotations

from typing import Any

from app.ml.reward_model import RewardBreakdown, RewardConfig, compute_multi_objective_reward


def evaluate_and_compute_reward(
    experiment_config: dict[str, Any] | None,
    quality_score: float,
    latency_ms: float,
    actual_cost: float,
    success: bool,
) -> RewardBreakdown:
    """Resolve experiment reward weights and compute normalized component rewards."""
    cfg_dict = (experiment_config or {}).get("reward_weights") or {}
    cfg = RewardConfig.from_dict(cfg_dict)
    return compute_multi_objective_reward(
        quality_score=quality_score,
        latency_ms=latency_ms,
        actual_cost=actual_cost,
        success=success,
        config=cfg,
    )
