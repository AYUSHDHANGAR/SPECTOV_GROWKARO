from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class RewardConfig:
    w_quality: float = 0.60
    w_latency: float = 0.15
    w_cost: float = 0.20
    w_failure: float = 0.35
    max_latency_ms: float = 4000.0
    max_cost_usd: float = 0.05
    quality_threshold: float = 0.45
    min_reward: float = -1.0
    max_reward: float = 1.0

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "RewardConfig":
        if not data:
            return cls()
        return cls(
            w_quality=float(data.get("w_quality", 0.60)),
            w_latency=float(data.get("w_latency", 0.15)),
            w_cost=float(data.get("w_cost", 0.20)),
            w_failure=float(data.get("w_failure", 0.35)),
            max_latency_ms=max(1.0, float(data.get("max_latency_ms", 4000.0))),
            max_cost_usd=max(1e-6, float(data.get("max_cost_usd", 0.05))),
            quality_threshold=float(data.get("quality_threshold", 0.45)),
            min_reward=float(data.get("min_reward", -1.0)),
            max_reward=float(data.get("max_reward", 1.0)),
        )


@dataclass(frozen=True)
class RewardBreakdown:
    total_reward: float
    normalized_quality: float
    normalized_latency: float
    normalized_cost: float
    failure_flag: float
    quality_component: float
    latency_component: float
    cost_component: float
    failure_component: float
    quality_gate_passed: bool
    safety_penalty: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_reward": round(self.total_reward, 6),
            "normalized_quality": round(self.normalized_quality, 6),
            "normalized_latency": round(self.normalized_latency, 6),
            "normalized_cost": round(self.normalized_cost, 6),
            "failure_flag": self.failure_flag,
            "quality_component": round(self.quality_component, 6),
            "latency_component": round(self.latency_component, 6),
            "cost_component": round(self.cost_component, 6),
            "failure_component": round(self.failure_component, 6),
            "quality_gate_passed": self.quality_gate_passed,
            "safety_penalty": round(self.safety_penalty, 6),
        }


def compute_multi_objective_reward(
    quality_score: float,
    latency_ms: float,
    actual_cost: float,
    success: bool,
    config: RewardConfig | None = None,
) -> RewardBreakdown:
    """Compute normalized, quality-gated multi-objective reward.

    Formula:
        R = w_q * Quality - w_l * NormLatency - w_c * NormCost - w_f * FailurePenalty

    Safety guard: if quality_score < quality_threshold or success is False,
    a cheap/fast route cannot receive a net positive reward.
    """
    cfg = config or RewardConfig()
    norm_q = min(1.0, max(0.0, float(quality_score)))
    norm_l = min(1.0, max(0.0, float(latency_ms) / cfg.max_latency_ms))
    norm_c = min(1.0, max(0.0, float(actual_cost) / cfg.max_cost_usd))
    failure_flag = 0.0 if success else 1.0

    q_comp = cfg.w_quality * norm_q
    l_comp = cfg.w_latency * norm_l
    c_comp = cfg.w_cost * norm_c
    f_comp = cfg.w_failure * failure_flag

    raw_reward = q_comp - l_comp - c_comp - f_comp
    quality_gate_passed = success and (norm_q >= cfg.quality_threshold)
    safety_penalty = 0.0

    if not quality_gate_passed:
        # Prevent cheap broken outputs from earning positive reward
        shortfall = max(0.0, cfg.quality_threshold - norm_q)
        safety_penalty = 0.25 + shortfall * 0.5
        raw_reward = min(-0.05, raw_reward - safety_penalty)

    clipped = min(cfg.max_reward, max(cfg.min_reward, raw_reward))
    return RewardBreakdown(
        total_reward=clipped,
        normalized_quality=norm_q,
        normalized_latency=norm_l,
        normalized_cost=norm_c,
        failure_flag=failure_flag,
        quality_component=q_comp,
        latency_component=-l_comp,
        cost_component=-c_comp,
        failure_component=-f_comp,
        quality_gate_passed=quality_gate_passed,
        safety_penalty=-safety_penalty,
    )
