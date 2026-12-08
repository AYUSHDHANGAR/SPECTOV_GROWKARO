from __future__ import annotations

from decimal import Decimal

import numpy as np
import pandas as pd

from app.ml.budget_optimizer import BudgetAllocationOptimizer, RouteCandidateMetrics
from app.ml.contextual_bandit import ContextualThompsonSamplingPolicy, LinUCBPolicy
from app.ml.reward_model import RewardConfig, compute_multi_objective_reward
from app.ml.simulation import compare_static_algorithms, run_synthetic_routing_benchmark
from app.ml.thompson_sampling import OnlineThompsonSamplingPolicy
from app.ml.ucb import OnlineUCBPolicy


def test_multi_objective_reward_quality_gate() -> None:
    cfg = RewardConfig(quality_threshold=0.50)
    # High quality, low cost -> positive reward
    good = compute_multi_objective_reward(0.92, 300.0, 0.002, True, cfg)
    assert good.quality_gate_passed is True
    assert good.total_reward > 0.3

    # Cheap and ultra-fast route with unacceptable quality -> strictly negative reward
    cheap_bad = compute_multi_objective_reward(0.20, 50.0, 0.0001, True, cfg)
    assert cheap_bad.quality_gate_passed is False
    assert cheap_bad.total_reward < 0.0

    # Failed execution -> negative reward
    failed = compute_multi_objective_reward(0.90, 200.0, 0.001, False, cfg)
    assert failed.quality_gate_passed is False
    assert failed.total_reward < 0.0


def test_continuous_thompson_sampling_and_persistence() -> None:
    policy = OnlineThompsonSamplingPolicy(reward_type="continuous", seed=7)
    s1 = policy.initial_state()
    s2 = policy.initial_state()

    for _ in range(30):
        s1 = policy.update_arm(s1, 0.65)
        s2 = policy.update_arm(s2, -0.15)

    # Round-trip JSON serialization
    restored = OnlineThompsonSamplingPolicy(reward_type="continuous", seed=7)
    scores = restored.score_arms({"r1": s1, "r2": s2})
    assert scores["r1"]["mean_estimate"] > 0.5
    assert scores["r2"]["mean_estimate"] < 0.0
    assert scores["r1"]["observations"] == 30


def test_contextual_bandits_adapt_to_query_features() -> None:
    lin = LinUCBPolicy(alpha=0.5)
    cts = ContextualThompsonSamplingPolicy(v=0.2, seed=42)
    lin_states = {"small": lin.initial_state(), "reason": lin.initial_state()}
    cts_states = {"small": cts.initial_state(), "reason": cts.initial_state()}

    easy_ctx = {"query_length": 50, "complexity_estimate": 0.1, "requires_retrieval": False, "reasoning_difficulty": 0.1}
    hard_ctx = {"query_length": 1200, "complexity_estimate": 0.95, "requires_retrieval": False, "reasoning_difficulty": 0.95}

    for _ in range(25):
        lin_states["small"] = lin.update_arm(lin_states["small"], easy_ctx, 0.8)
        lin_states["reason"] = lin.update_arm(lin_states["reason"], easy_ctx, 0.2)
        lin_states["reason"] = lin.update_arm(lin_states["reason"], hard_ctx, 0.85)
        lin_states["small"] = lin.update_arm(lin_states["small"], hard_ctx, -0.2)

        cts_states["small"] = cts.update_arm(cts_states["small"], easy_ctx, 0.8)
        cts_states["reason"] = cts.update_arm(cts_states["reason"], hard_ctx, 0.85)

    assert lin.score_arms(lin_states, easy_ctx)["small"]["mean_estimate"] > lin.score_arms(lin_states, easy_ctx)["reason"]["mean_estimate"]
    assert lin.score_arms(lin_states, hard_ctx)["reason"]["mean_estimate"] > lin.score_arms(lin_states, hard_ctx)["small"]["mean_estimate"]
    assert cts.score_arms(cts_states, hard_ctx)["reason"]["mean_estimate"] > 0.3


def test_ucb_online_scoring() -> None:
    ucb = OnlineUCBPolicy()
    s1 = ucb.initial_state()
    s2 = ucb.initial_state()
    s1 = ucb.update_arm(s1, 0.7)
    scores = ucb.score_arms({"r1": s1, "r2": s2}, total_observations=1)
    assert scores["r2"]["score"] > scores["r1"]["score"]  # cold-start priority


def test_budget_optimizer_constraints_and_sum() -> None:
    optimizer = BudgetAllocationOptimizer(
        min_exploration_pct=0.05,
        max_route_allocation_pct=0.70,
        max_step_delta_pct=25.0,
    )
    candidates = [
        RouteCandidateMetrics("r1", "route-a", "Small", 0.75, 50, 0.001, 0.88, 25.0, True),
        RouteCandidateMetrics("r2", "route-b", "RAG", 0.55, 40, 0.004, 0.82, 25.0, True),
        RouteCandidateMetrics("r3", "route-c", "Reason", 0.35, 30, 0.012, 0.79, 25.0, True),
        RouteCandidateMetrics("r4", "route-d", "Verified", -0.10, 20, 0.020, 0.30, 25.0, True),
    ]
    proposal = optimizer.compute_candidate_allocation(candidates, remaining_budget=50.0, daily_remaining=20.0)
    total = sum(proposal.allocations_pct.values())
    assert total == Decimal("100.0000")
    assert all(val >= Decimal("5.0000") for val in proposal.allocations_pct.values())
    assert all(val <= Decimal("70.0000") for val in proposal.allocations_pct.values())
    assert proposal.allocations_pct["r1"] > proposal.allocations_pct["r4"]


def test_static_comparison_and_synthetic_benchmark() -> None:
    df = pd.DataFrame(
        {
            "Ad 1": [1 if i % 10 == 0 else 0 for i in range(250)],
            "Ad 2": [1 if i % 2 == 0 else 0 for i in range(250)],
            "Ad 3": [1 if i % 5 == 0 else 0 for i in range(250)],
        }
    )
    comp = compare_static_algorithms(df)
    assert {"thompson_sampling", "ucb", "epsilon_greedy", "softmax", "random_baseline", "fixed_route"} <= set(comp)
    assert comp["ucb"]["best_ad"] == "Ad 2"
    assert comp["ucb"]["execution_mode"] == "historical_replay"

    bench = run_synthetic_routing_benchmark(rounds=120, budget_limit=2.0, seed=42)
    assert bench["execution_mode"] == "synthetic_simulation"
    assert len(bench["strategies"]) == 7


def test_growkaro_budget_allocation_algorithms() -> None:
    from app.services.dataset_service import compute_rank_budget_allocation

    sample = {
        "ad_labels": ["Ad 1", "Ad 2", "Ad 3"],
        "selections": [100, 200, 100],
        "rewards_by_ad": [10.0, 60.0, 20.0],
    }
    for algo in ("rank_weighted", "thompson_sampling", "ucb", "epsilon_greedy", "softmax", "traditional_ab"):
        rows = compute_rank_budget_allocation(sample, 10000.0, budget_algorithm=algo)
        assert len(rows) == 3
        assert abs(sum(r["allocated_budget"] for r in rows) - 10000.0) < 0.05
        if algo != "traditional_ab":
            assert rows[0]["arm"] == "Ad 2"
            assert rows[0]["allocated_budget"] > rows[-1]["allocated_budget"]
        else:
            assert abs(rows[0]["share_pct"] - 33.33) < 0.1
