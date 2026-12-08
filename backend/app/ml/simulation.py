from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from app.ml.contextual_bandit import ContextualThompsonSamplingPolicy, LinUCBPolicy
from app.ml.reward_model import RewardConfig, compute_multi_objective_reward


@dataclass
class StaticBanditResult:
    algorithm: str
    execution_mode: str
    ad_labels: list[str]
    selections: list[int]
    rewards_by_ad: list[float]
    selected_ads: list[int]
    cumulative_rewards: list[dict[str, float]]
    rolling_ctr: list[dict[str, float]]
    confidence_intervals: list[dict[str, float]]
    total_reward: float
    ctr: float
    regret: float
    best_ad: str
    exploration_ratio: float
    exploitation_ratio: float
    convergence_round: int | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "algorithm": self.algorithm,
            "execution_mode": self.execution_mode,
            "ad_labels": self.ad_labels,
            "selections": self.selections,
            "rewards_by_ad": self.rewards_by_ad,
            "selected_ads": self.selected_ads,
            "cumulative_rewards": self.cumulative_rewards,
            "rolling_ctr": self.rolling_ctr,
            "confidence_intervals": self.confidence_intervals,
            "total_reward": self.total_reward,
            "ctr": self.ctr,
            "regret": self.regret,
            "best_ad": self.best_ad,
            "exploration_ratio": self.exploration_ratio,
            "exploitation_ratio": self.exploitation_ratio,
            "convergence_round": self.convergence_round,
        }


class StaticBanditModel(ABC):
    """Refactored from GrowKaro's BanditModel for static binary/continuous replay."""

    algorithm_name = "base"

    def __init__(self, random_state: int | None = 42, execution_mode: str = "historical_replay") -> None:
        self.random = np.random.default_rng(random_state)
        self.execution_mode = execution_mode

    def fit(self, data: pd.DataFrame | np.ndarray) -> StaticBanditResult:
        frame = self._to_frame(data)
        values = frame.to_numpy(dtype=float)
        self._validate_matrix(values)

        selections = np.zeros(values.shape[1], dtype=int)
        rewards_by_ad = np.zeros(values.shape[1], dtype=float)
        selected_ads: list[int] = []
        cumulative_rewards: list[dict[str, float]] = []
        rolling_ctr: list[dict[str, float]] = []
        total_reward = 0.0
        checkpoint = max(1, values.shape[0] // 100)

        for round_index, row in enumerate(values):
            ad_index = self.select_arm(round_index, selections, rewards_by_ad)
            reward = float(row[ad_index])
            selections[ad_index] += 1
            rewards_by_ad[ad_index] += reward
            selected_ads.append(int(ad_index))
            total_reward += reward

            if round_index == 0 or (round_index + 1) % checkpoint == 0 or round_index == values.shape[0] - 1:
                round_number = round_index + 1
                cumulative_rewards.append({"round": round_number, "reward": total_reward})
                rolling_ctr.append({"round": round_number, "ctr": total_reward / round_number})

        return self._build_result(
            frame, selections, rewards_by_ad, selected_ads, cumulative_rewards, rolling_ctr, total_reward
        )

    @abstractmethod
    def select_arm(self, round_index: int, selections: np.ndarray, rewards_by_ad: np.ndarray) -> int:
        raise NotImplementedError

    def _build_result(
        self,
        frame: pd.DataFrame,
        selections: np.ndarray,
        rewards_by_ad: np.ndarray,
        selected_ads: list[int],
        cumulative_rewards: list[dict[str, float]],
        rolling_ctr: list[dict[str, float]],
        total_reward: float,
    ) -> StaticBanditResult:
        ad_labels = [str(col) for col in frame.columns]
        best_index = int(np.argmax(selections))
        rates = frame.mean(axis=0).to_numpy(dtype=float)
        best_possible_rate = float(np.max(rates))
        regret = max(0.0, best_possible_rate * len(frame) - total_reward)
        exploration_count = sum(1 for ad in selected_ads if ad != best_index)
        convergence_round = self._detect_convergence(selected_ads, best_index)

        return StaticBanditResult(
            algorithm=self.algorithm_name,
            execution_mode=self.execution_mode,
            ad_labels=ad_labels,
            selections=selections.astype(int).tolist(),
            rewards_by_ad=rewards_by_ad.astype(float).tolist(),
            selected_ads=selected_ads,
            cumulative_rewards=cumulative_rewards,
            rolling_ctr=rolling_ctr,
            confidence_intervals=self._confidence_intervals(ad_labels, selections, rewards_by_ad, len(frame)),
            total_reward=float(total_reward),
            ctr=float(total_reward / max(len(frame), 1)),
            regret=float(regret),
            best_ad=ad_labels[best_index],
            exploration_ratio=float(exploration_count / max(len(selected_ads), 1)),
            exploitation_ratio=float(1 - exploration_count / max(len(selected_ads), 1)),
            convergence_round=convergence_round,
        )

    def _confidence_intervals(
        self, labels: list[str], selections: np.ndarray, rewards_by_ad: np.ndarray, total_rounds: int
    ) -> list[dict[str, float]]:
        intervals: list[dict[str, float]] = []
        for idx, label in enumerate(labels):
            if selections[idx] == 0:
                average = 0.0
                delta = 0.0
            else:
                average = float(rewards_by_ad[idx] / selections[idx])
                delta = float(np.sqrt((3 / 2) * np.log(total_rounds + 1) / selections[idx]))
            intervals.append(
                {
                    "ad": label,
                    "average_reward": average,
                    "lower": max(0.0, average - delta),
                    "upper": min(1.0, average + delta),
                    "raw_upper_bound": average + delta,
                }
            )
        return intervals

    @staticmethod
    def _detect_convergence(selected_ads: list[int], best_index: int) -> int | None:
        window = min(250, max(20, len(selected_ads) // 20))
        if len(selected_ads) < window:
            return None
        for idx in range(window, len(selected_ads) + 1):
            if selected_ads[idx - window : idx].count(best_index) / window >= 0.8:
                return idx
        return None

    @staticmethod
    def _to_frame(data: pd.DataFrame | np.ndarray) -> pd.DataFrame:
        if isinstance(data, pd.DataFrame):
            return data.copy()
        return pd.DataFrame(data, columns=[f"Ad {i + 1}" for i in range(data.shape[1])])

    @staticmethod
    def _validate_matrix(values: np.ndarray) -> None:
        if values.ndim != 2 or values.shape[0] == 0 or values.shape[1] == 0:
            raise ValueError("Dataset must contain at least one row and one arm column.")
        if np.isnan(values).any() or np.isinf(values).any():
            raise ValueError("Dataset contains invalid NaN or infinite values.")


class StaticUCBModel(StaticBanditModel):
    algorithm_name = "ucb"

    def select_arm(self, round_index: int, selections: np.ndarray, rewards_by_ad: np.ndarray) -> int:
        unselected = np.where(selections == 0)[0]
        if len(unselected) > 0:
            return int(unselected[0])
        averages = rewards_by_ad / selections
        deltas = np.sqrt((1.5 * math.log(round_index + 1)) / selections)
        return int(np.argmax(averages + deltas))


class StaticThompsonSamplingModel(StaticBanditModel):
    algorithm_name = "thompson_sampling"

    def select_arm(self, round_index: int, selections: np.ndarray, rewards_by_ad: np.ndarray) -> int:
        successes = np.maximum(0.0, rewards_by_ad) + 1.0
        failures = np.maximum(0.0, selections - rewards_by_ad) + 1.0
        samples = self.random.beta(successes, failures)
        return int(np.argmax(samples))


class StaticEpsilonGreedyModel(StaticBanditModel):
    algorithm_name = "epsilon_greedy"

    def __init__(self, epsilon: float = 0.1, random_state: int | None = 42, execution_mode: str = "historical_replay") -> None:
        super().__init__(random_state=random_state, execution_mode=execution_mode)
        self.epsilon = epsilon

    def select_arm(self, round_index: int, selections: np.ndarray, rewards_by_ad: np.ndarray) -> int:
        unselected = np.where(selections == 0)[0]
        if len(unselected) > 0:
            return int(unselected[0])
        if self.random.random() < self.epsilon:
            return int(self.random.integers(0, len(selections)))
        return int(np.argmax(rewards_by_ad / np.maximum(selections, 1)))


class StaticSoftmaxModel(StaticBanditModel):
    algorithm_name = "softmax"

    def __init__(self, temperature: float = 0.15, random_state: int | None = 42, execution_mode: str = "historical_replay") -> None:
        super().__init__(random_state=random_state, execution_mode=execution_mode)
        self.temperature = max(temperature, 0.01)

    def select_arm(self, round_index: int, selections: np.ndarray, rewards_by_ad: np.ndarray) -> int:
        unselected = np.where(selections == 0)[0]
        if len(unselected) > 0:
            return int(unselected[0])
        averages = rewards_by_ad / np.maximum(selections, 1)
        scaled = np.exp((averages - np.max(averages)) / self.temperature)
        probs = scaled / np.sum(scaled)
        return int(self.random.choice(len(selections), p=probs))


class StaticRandomBaselineModel(StaticBanditModel):
    algorithm_name = "random_baseline"

    def select_arm(self, round_index: int, selections: np.ndarray, rewards_by_ad: np.ndarray) -> int:
        return int(self.random.integers(0, len(selections)))


class StaticFixedRouteModel(StaticBanditModel):
    algorithm_name = "fixed_route"

    def __init__(self, arm_index: int = 0, random_state: int | None = 42, execution_mode: str = "historical_replay") -> None:
        super().__init__(random_state=random_state, execution_mode=execution_mode)
        self.arm_index = arm_index

    def select_arm(self, round_index: int, selections: np.ndarray, rewards_by_ad: np.ndarray) -> int:
        return min(max(0, self.arm_index), len(selections) - 1)


def get_static_model(
    algorithm: str,
    parameters: dict[str, Any] | None = None,
    execution_mode: str = "historical_replay",
) -> StaticBanditModel:
    params = parameters or {}
    norm = algorithm.lower().replace("-", "_")
    seed = params.get("random_state", 42)
    if norm == "ucb":
        return StaticUCBModel(random_state=seed, execution_mode=execution_mode)
    if norm == "thompson_sampling":
        return StaticThompsonSamplingModel(random_state=seed, execution_mode=execution_mode)
    if norm == "epsilon_greedy":
        return StaticEpsilonGreedyModel(epsilon=float(params.get("epsilon", 0.1)), random_state=seed, execution_mode=execution_mode)
    if norm == "softmax":
        return StaticSoftmaxModel(temperature=float(params.get("temperature", 0.15)), random_state=seed, execution_mode=execution_mode)
    if norm == "random_baseline":
        return StaticRandomBaselineModel(random_state=seed, execution_mode=execution_mode)
    if norm == "fixed_route":
        return StaticFixedRouteModel(arm_index=int(params.get("arm_index", 0)), random_state=seed, execution_mode=execution_mode)
    raise ValueError(f"Unsupported static bandit algorithm: {algorithm}")


def compare_static_algorithms(
    data: pd.DataFrame,
    algorithms: list[str] | None = None,
    execution_mode: str = "historical_replay",
    parameters: dict[str, Any] | None = None,
) -> dict[str, dict[str, Any]]:
    algos = algorithms or ["thompson_sampling", "ucb", "epsilon_greedy", "softmax", "random_baseline", "fixed_route"]
    return {
        algo: get_static_model(algo, parameters=parameters, execution_mode=execution_mode).fit(data).to_dict()
        for algo in algos
    }


def run_synthetic_routing_benchmark(
    rounds: int = 400,
    budget_limit: float = 5.0,
    seed: int = 42,
) -> dict[str, Any]:
    """Reproducible synthetic benchmark comparing 6 routing strategies on Routes A-D.

    Explicitly tagged as execution_mode='synthetic_simulation'. Never claims live data.
    """
    rng = np.random.default_rng(seed)
    routes = ["route-a-small", "route-b-rag", "route-c-reasoning", "route-d-verified"]
    costs = {"route-a-small": 0.0012, "route-b-rag": 0.0045, "route-c-reasoning": 0.0120, "route-d-verified": 0.0195}
    base_latencies = {"route-a-small": 280.0, "route-b-rag": 760.0, "route-c-reasoning": 1650.0, "route-d-verified": 2300.0}
    reward_cfg = RewardConfig()

    # Generate reproducible synthetic queries with true latent route quality profiles
    queries: list[dict[str, Any]] = []
    for _ in range(rounds):
        difficulty = float(rng.uniform(0.05, 0.98))
        needs_rag = bool(rng.random() < 0.35)
        q_domain = str(rng.choice(["general", "knowledge", "coding", "math", "analysis"]))
        ctx = {
            "query_length": int(rng.integers(40, 1400)),
            "complexity_estimate": difficulty,
            "requires_retrieval": needs_rag,
            "requires_tool": False,
            "reasoning_difficulty": difficulty,
            "latency_constraint_ms": float(rng.choice([900.0, 2000.0, 3500.0])),
            "available_budget_ratio": 1.0,
            "domain": q_domain,
            "route_availability_ratio": 1.0,
        }
        # True quality depends on query properties
        qualities = {
            "route-a-small": float(np.clip(0.92 - 0.58 * difficulty - (0.22 if needs_rag else 0.0) + rng.normal(0, 0.03), 0.1, 0.99)),
            "route-b-rag": float(np.clip((0.90 if needs_rag else 0.72) - 0.25 * max(0.0, difficulty - 0.65) + rng.normal(0, 0.03), 0.1, 0.99)),
            "route-c-reasoning": float(np.clip(0.84 + 0.11 * difficulty - (0.12 if needs_rag else 0.0) + rng.normal(0, 0.03), 0.1, 0.99)),
            "route-d-verified": float(np.clip(0.91 + 0.07 * difficulty + rng.normal(0, 0.02), 0.1, 0.99)),
        }
        queries.append({"context": ctx, "qualities": qualities})

    strategies = [
        "always_small",
        "always_large",
        "fixed_rag",
        "random_routing",
        "rule_based",
        "contextual_thompson_sampling",
        "linucb",
    ]
    results: list[dict[str, Any]] = []

    # Compute oracle reward per query within per-query evaluation (unconstrained oracle reference)
    oracle_rewards: list[float] = []
    for item in queries:
        best_r = max(
            compute_multi_objective_reward(
                item["qualities"][r], base_latencies[r], costs[r], True, reward_cfg
            ).total_reward
            for r in routes
        )
        oracle_rewards.append(best_r)

    for strat in strategies:
        spent = 0.0
        total_quality = 0.0
        total_latency = 0.0
        total_reward = 0.0
        successes = 0
        regret = 0.0
        route_counts = {r: 0 for r in routes}

        cts = ContextualThompsonSamplingPolicy(seed=seed)
        lin = LinUCBPolicy()
        states = {
            r: (cts.initial_state() if strat == "contextual_thompson_sampling" else lin.initial_state())
            for r in routes
        }
        strat_rng = np.random.default_rng(seed + 17)

        for idx, item in enumerate(queries):
            ctx = dict(item["context"])
            ctx["available_budget_ratio"] = max(0.0, (budget_limit - spent) / max(budget_limit, 1e-6))

            if strat == "always_small":
                chosen = "route-a-small"
            elif strat == "always_large":
                chosen = "route-c-reasoning"
            elif strat == "fixed_rag":
                chosen = "route-b-rag"
            elif strat == "random_routing":
                chosen = str(strat_rng.choice(routes))
            elif strat == "rule_based":
                if ctx["requires_retrieval"]:
                    chosen = "route-b-rag"
                elif ctx["reasoning_difficulty"] > 0.72:
                    chosen = "route-d-verified"
                elif ctx["reasoning_difficulty"] > 0.45:
                    chosen = "route-c-reasoning"
                else:
                    chosen = "route-a-small"
            elif strat == "contextual_thompson_sampling":
                scores = cts.score_arms(states, ctx)
                chosen = max(scores, key=lambda r: scores[r]["score"])
            else:  # linucb
                scores = lin.score_arms(states, ctx)
                chosen = max(scores, key=lambda r: scores[r]["score"])

            # Budget exhaustion fallback to cheap small route
            if spent + costs[chosen] > budget_limit and spent + costs["route-a-small"] <= budget_limit:
                chosen = "route-a-small"

            cost = costs[chosen]
            latency = base_latencies[chosen] + float(strat_rng.normal(0, base_latencies[chosen] * 0.08))
            latency = max(50.0, latency)
            quality = item["qualities"][chosen]
            ok = spent + cost <= budget_limit and quality >= 0.40
            if spent + cost <= budget_limit:
                spent += cost
            else:
                ok = False
                quality = 0.0

            breakdown = compute_multi_objective_reward(quality, latency, cost, ok, reward_cfg)
            total_quality += quality
            total_latency += latency
            total_reward += breakdown.total_reward
            successes += 1 if ok else 0
            regret += max(0.0, oracle_rewards[idx] - breakdown.total_reward)
            route_counts[chosen] += 1

            if strat == "contextual_thompson_sampling":
                states[chosen] = cts.update_arm(states[chosen], ctx, breakdown.total_reward)
            elif strat == "linucb":
                states[chosen] = lin.update_arm(states[chosen], ctx, breakdown.total_reward)

        results.append(
            {
                "strategy": strat,
                "execution_mode": "synthetic_simulation",
                "rounds": rounds,
                "avg_quality": round(total_quality / rounds, 4),
                "avg_latency_ms": round(total_latency / rounds, 2),
                "total_cost_usd": round(spent, 4),
                "cost_per_success_usd": round(spent / max(successes, 1), 6),
                "success_rate": round(successes / rounds, 4),
                "failure_rate": round(1.0 - successes / rounds, 4),
                "budget_utilization": round(min(1.0, spent / max(budget_limit, 1e-6)), 4),
                "cumulative_reward": round(total_reward, 4),
                "cumulative_regret": round(regret, 4),
                "route_counts": route_counts,
            }
        )

    return {
        "execution_mode": "synthetic_simulation",
        "rounds": rounds,
        "budget_limit_usd": budget_limit,
        "seed": seed,
        "strategies": results,
    }


def run_self_optimizing_graph_benchmark(
    rounds: int = 300,
    budget_limit: float = 3.0,
    seed: int = 42,
) -> dict[str, Any]:
    """Compare NeuroRoute's dynamic Complexity->Graph->Confidence->Escalation architecture vs. fixed pipelines."""
    from app.ml.graph_planner import ComplexityEstimator, ComputationalGraphPlanner, estimate_execution_confidence

    rng = np.random.default_rng(seed)
    reward_cfg = RewardConfig()
    estimator = ComplexityEstimator()
    planner = ComputationalGraphPlanner()

    workload: list[dict[str, Any]] = []
    for i in range(rounds):
        bucket = float(rng.random())
        if bucket < 0.45:
            # Easy direct query (some have hidden ambiguity triggering escalation)
            hidden_ambig = float(rng.random()) < 0.12
            prompt = f"Summarize status code {200 + (i % 5)} briefly."
            ctx = {"complexity_estimate": float(rng.uniform(0.12, 0.30)), "requires_retrieval": False, "requires_tool": False, "domain": "general"}
            mods: list[str] = []
            risk = "low"
            true_q = {
                "small": 0.61 if hidden_ambig else float(rng.uniform(0.86, 0.94)),
                "medium": float(rng.uniform(0.88, 0.95)),
                "reasoning": float(rng.uniform(0.90, 0.96)),
                "verifier": float(rng.uniform(0.92, 0.98)),
            }
        elif bucket < 0.80:
            # Moderate RAG + optional tool query
            needs_tool = float(rng.random()) < 0.5
            prompt = f"According to policy guidelines, calculate ({100 + i} * 0.04) + 12." if needs_tool else "According to policy guidelines, explain budget pacing rules."
            ctx = {"complexity_estimate": float(rng.uniform(0.42, 0.66)), "requires_retrieval": True, "requires_tool": needs_tool, "domain": "knowledge"}
            mods = []
            risk = "medium"
            true_q = {
                "small": float(rng.uniform(0.32, 0.48)),
                "medium": float(rng.uniform(0.84, 0.93)),
                "reasoning": float(rng.uniform(0.86, 0.94)),
                "verifier": float(rng.uniform(0.89, 0.96)),
            }
        else:
            # High-risk / multimodal query
            has_vision = float(rng.random()) < 0.45
            prompt = f"Audit chart anomaly and prove safety compliance for spend={200 + i}, revenue={500 + i}."
            ctx = {"complexity_estimate": float(rng.uniform(0.75, 0.94)), "requires_retrieval": True, "requires_tool": True, "domain": "finance"}
            mods = ["vision"] if has_vision else []
            risk = "high"
            true_q = {
                "small": float(rng.uniform(0.20, 0.38)),
                "medium": float(rng.uniform(0.55, 0.69)),
                "reasoning": float(rng.uniform(0.82, 0.90)),
                "verifier": float(rng.uniform(0.91, 0.97)),
            }
        workload.append({"prompt": prompt, "ctx": ctx, "mods": mods, "risk": risk, "true_q": true_q})

    pipelines = [
        "fixed_small_only",
        "fixed_medium_rag",
        "fixed_large_verified",
        "neuroroute_self_optimizing_graph",
    ]
    summary_rows: list[dict[str, Any]] = []

    for pipe in pipelines:
        spent = 0.0
        total_q = 0.0
        total_lat = 0.0
        total_rew = 0.0
        successes = 0
        escalations_total = 0
        early_terminations = 0

        for item in workload:
            if pipe == "fixed_small_only":
                cost, lat = 0.0012, 120.0
                if spent + cost <= budget_limit:
                    spent += cost
                    q = item["true_q"]["small"]
                    ok = q >= 0.45
                else:
                    q, ok, cost, lat = 0.0, False, 0.0, 15.0
                early_terminations += 1
            elif pipe == "fixed_medium_rag":
                cost, lat = 0.0047, 600.0
                if spent + cost <= budget_limit:
                    spent += cost
                    q = item["true_q"]["medium"]
                    ok = q >= 0.45
                else:
                    q, ok, cost, lat = 0.0, False, 0.0, 15.0
            elif pipe == "fixed_large_verified":
                cost, lat = 0.0195, 2500.0
                if spent + cost <= budget_limit:
                    spent += cost
                    q = item["true_q"]["verifier"]
                    ok = q >= 0.45
                else:
                    q, ok, cost, lat = 0.0, False, 0.0, 15.0
            else:
                # NeuroRoute Self-Optimizing Computational Graph
                ass = estimator.assess(item["prompt"], item["ctx"], item["mods"], item["risk"], max(0.0, budget_limit - spent))
                plan = planner.build_plan(ass, confidence_threshold=0.74)
                cost = plan.estimated_cost
                lat = plan.estimated_latency_ms
                tier = plan.primary_model_tier
                has_ver = any(n.node_id == "verifier" for n in plan.nodes)
                if spent + cost <= budget_limit:
                    spent += cost
                    q = item["true_q"]["verifier"] if has_ver else item["true_q"][tier]
                    conf, _ = estimate_execution_confidence(
                        ass, tier, q, 2 if ass.needs_retrieval else 0, {"success": True} if ass.needs_tool else None, True if has_ver else None
                    )
                    if conf < 0.74 and (spent + 0.0045) <= budget_limit:
                        escalations_total += 1
                        spent += 0.0045
                        cost += 0.0045
                        lat += 520.0
                        q = max(q, item["true_q"]["medium" if tier == "small" else "verifier"])
                    else:
                        early_terminations += 1
                    ok = q >= 0.45
                else:
                    # Fallback cheap small route if budget is nearly depleted
                    if spent + 0.0012 <= budget_limit:
                        spent += 0.0012
                        cost, lat = 0.0012, 120.0
                        q = item["true_q"]["small"]
                        ok = q >= 0.45
                    else:
                        q, ok, cost, lat = 0.0, False, 0.0, 15.0

            br = compute_multi_objective_reward(q, lat, cost, ok, reward_cfg)
            total_q += q
            total_lat += lat
            total_rew += br.total_reward
            successes += 1 if ok else 0

        summary_rows.append(
            {
                "pipeline": pipe,
                "execution_mode": "synthetic_simulation",
                "rounds": rounds,
                "avg_quality": round(total_q / rounds, 4),
                "avg_latency_ms": round(total_lat / rounds, 2),
                "total_cost_usd": round(spent, 4),
                "cost_per_success_usd": round(spent / max(successes, 1), 6),
                "success_rate": round(successes / rounds, 4),
                "budget_utilization": round(min(1.0, spent / max(budget_limit, 1e-6)), 4),
                "escalation_rate_pct": round(escalations_total / rounds * 100.0, 2),
                "early_termination_pct": round(early_terminations / rounds * 100.0, 2),
                "cumulative_reward": round(total_rew, 4),
            }
        )

    best_fixed_reward = max(r["cumulative_reward"] for r in summary_rows if r["pipeline"] != "neuroroute_self_optimizing_graph")
    nr_reward = next(r["cumulative_reward"] for r in summary_rows if r["pipeline"] == "neuroroute_self_optimizing_graph")
    lift_pct = round(((nr_reward - best_fixed_reward) / max(abs(best_fixed_reward), 1e-6)) * 100.0, 2)

    return {
        "execution_mode": "synthetic_simulation",
        "rounds": rounds,
        "budget_limit_usd": budget_limit,
        "seed": seed,
        "reward_lift_over_best_fixed_pct": lift_pct,
        "pipelines": summary_rows,
    }
