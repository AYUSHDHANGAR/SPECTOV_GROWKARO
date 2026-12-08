from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any


@dataclass(frozen=True)
class RouteCandidateMetrics:
    route_id: str
    route_key: str
    name: str
    mean_reward: float
    observations: int
    avg_cost: float
    avg_quality: float
    current_allocation_pct: float
    available: bool
    route_cap_remaining: float | None = None


@dataclass(frozen=True)
class AllocationProposal:
    allocations_pct: dict[str, Decimal]
    rationale: str
    metrics: dict[str, Any]


def _quantize_pct(val: float) -> Decimal:
    return Decimal(str(val)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


class BudgetAllocationOptimizer:
    """Separates traffic/budget allocation optimization from online bandit reward estimation.

    Applies:
    - Route availability and cap filtering
    - Cost-efficiency-aware softmax scoring
    - Minimum exploration floor across eligible routes
    - Maximum per-route concentration cap (prevents premature 100% lock-in)
    - Gradual step damping between allocation versions
    - Exact 100.0000% sum normalization using Decimal arithmetic
    """

    def __init__(
        self,
        min_exploration_pct: float = 0.05,
        max_route_allocation_pct: float = 0.75,
        max_step_delta_pct: float = 20.0,
        temperature: float = 0.25,
    ) -> None:
        self.min_exploration_pct = min(0.4, max(0.0, min_exploration_pct))
        self.max_route_allocation_pct = min(1.0, max(0.1, max_route_allocation_pct))
        self.max_step_delta_pct = max(1.0, max_step_delta_pct)
        self.temperature = max(0.05, temperature)

    def compute_candidate_allocation(
        self,
        candidates: list[RouteCandidateMetrics],
        remaining_budget: float,
        daily_remaining: float,
    ) -> AllocationProposal:
        if not candidates:
            return AllocationProposal(allocations_pct={}, rationale="No routes registered.", metrics={})

        eligible = [
            c
            for c in candidates
            if c.available and (c.route_cap_remaining is None or c.route_cap_remaining > 1e-6)
        ]
        if not eligible:
            # Fallback: uniform over all routes at 0% budget or safety fallback
            equal = Decimal("100.0000") / Decimal(len(candidates))
            allocs = {c.route_id: equal.quantize(Decimal("0.0001")) for c in candidates}
            self._fix_decimal_sum(allocs)
            return AllocationProposal(
                allocations_pct=allocs,
                rationale="All routes unavailable or capped; reverted to balanced fallback distribution.",
                metrics={"eligible_routes": 0, "remaining_budget": remaining_budget},
            )

        # Budget stress factor: tighten cost awareness as budget drops below 25% of daily cap
        budget_pressure = 1.0
        if daily_remaining <= 0 or remaining_budget <= 0:
            budget_pressure = 3.0
        elif daily_remaining < 5.0:
            budget_pressure = 1.75

        # Score each eligible route using reward + UCB evidence bonus - cost pressure
        raw_scores: dict[str, float] = {}
        total_obs = sum(max(0, c.observations) for c in eligible) + 1
        for c in eligible:
            exploration_bonus = math.sqrt(0.5 * math.log(total_obs + 1) / max(1, c.observations))
            cost_penalty = budget_pressure * min(1.0, c.avg_cost * 25.0) * 0.15
            quality_bonus = 0.20 * c.avg_quality if c.observations > 0 else 0.10
            raw_scores[c.route_id] = c.mean_reward + exploration_bonus * 0.35 + quality_bonus - cost_penalty

        # Softmax weights over eligible routes
        max_score = max(raw_scores.values())
        exp_weights = {
            rid: math.exp(min(20.0, (score - max_score) / self.temperature))
            for rid, score in raw_scores.items()
        }
        weight_sum = sum(exp_weights.values()) or 1.0

        # Apply minimum exploration floor and max concentration cap
        n_el = len(eligible)
        effective_max = max(self.max_route_allocation_pct * 100.0, 100.0 / n_el)
        min_floor_total = min(self.min_exploration_pct * 100.0 * n_el, 50.0)
        per_route_floor = min_floor_total / n_el
        distributable = 100.0 - min_floor_total

        target_pct: dict[str, float] = {}
        for c in candidates:
            if c not in eligible:
                target_pct[c.route_id] = 0.0
                continue
            share = per_route_floor + distributable * (exp_weights[c.route_id] / weight_sum)
            target_pct[c.route_id] = min(effective_max, max(per_route_floor, share))

        # Re-normalize eligible targets to 100% respecting caps via water-filling projection
        target_pct = self._project_simplex_with_bounds(
            target_pct,
            eligible_ids=[c.route_id for c in eligible],
            lower=per_route_floor,
            upper=effective_max,
        )

        # Gradual step damping from current allocation
        damped_pct: dict[str, float] = {}
        for c in candidates:
            if c not in eligible:
                damped_pct[c.route_id] = 0.0
                continue
            curr = c.current_allocation_pct
            if curr <= 0.0 and total_obs <= n_el:
                damped_pct[c.route_id] = target_pct[c.route_id]
            else:
                delta = target_pct[c.route_id] - curr
                clipped_delta = max(-self.max_step_delta_pct, min(self.max_step_delta_pct, delta))
                damped_pct[c.route_id] = max(per_route_floor, min(effective_max, curr + clipped_delta))

        damped_pct = self._project_simplex_with_bounds(
            damped_pct,
            eligible_ids=[c.route_id for c in eligible],
            lower=per_route_floor,
            upper=effective_max,
        )

        decimal_allocs = {rid: _quantize_pct(val) for rid, val in damped_pct.items()}
        self._fix_decimal_sum(decimal_allocs, preferred_ids=[c.route_id for c in eligible])

        leader = max(eligible, key=lambda item: float(decimal_allocs[item.route_id]))
        rationale = (
            f"Allocated {decimal_allocs[leader.route_id]}% to top-performing route '{leader.name}' "
            f"(mean_reward={leader.mean_reward:.3f}, avg_quality={leader.avg_quality:.3f}, "
            f"avg_cost=${leader.avg_cost:.4f}) while preserving {per_route_floor:.1f}%+ exploration floor "
            f"across {n_el} eligible routes and capping max route share at {effective_max:.1f}%."
        )
        return AllocationProposal(
            allocations_pct=decimal_allocs,
            rationale=rationale,
            metrics={
                "eligible_routes": n_el,
                "leader_route": leader.route_key,
                "leader_share_pct": float(decimal_allocs[leader.route_id]),
                "budget_pressure": budget_pressure,
                "min_floor_pct": round(per_route_floor, 2),
                "max_cap_pct": round(effective_max, 2),
            },
        )

    @staticmethod
    def _project_simplex_with_bounds(
        values: dict[str, float],
        eligible_ids: list[str],
        lower: float,
        upper: float,
    ) -> dict[str, float]:
        result = dict(values)
        free = list(eligible_ids)
        remaining = 100.0
        for _ in range(len(eligible_ids) + 2):
            if not free:
                break
            free_sum = sum(result[rid] for rid in free)
            scale = remaining / free_sum if free_sum > 1e-9 else 0.0
            changed = False
            next_free: list[str] = []
            for rid in free:
                scaled = result[rid] * scale if free_sum > 1e-9 else remaining / len(free)
                if scaled < lower - 1e-6:
                    result[rid] = lower
                    remaining -= lower
                    changed = True
                elif scaled > upper + 1e-6:
                    result[rid] = upper
                    remaining -= upper
                    changed = True
                else:
                    result[rid] = scaled
                    next_free.append(rid)
            free = next_free
            if not changed:
                break
        return result

    @staticmethod
    def _fix_decimal_sum(allocs: dict[str, Decimal], preferred_ids: list[str] | None = None) -> None:
        if not allocs:
            return
        total = sum(allocs.values())
        diff = Decimal("100.0000") - total
        if diff == Decimal("0.0000"):
            return
        pool = preferred_ids or list(allocs.keys())
        target = max(pool, key=lambda k: allocs[k])
        allocs[target] = max(Decimal("0.0000"), allocs[target] + diff)
