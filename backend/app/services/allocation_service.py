from __future__ import annotations

import threading
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.ml.budget_optimizer import BudgetAllocationOptimizer, RouteCandidateMetrics
from app.models.orm import (
    BanditState,
    Budget,
    Experiment,
    InferenceRequest,
    InferenceResult,
    InferenceRoute,
    OptimizationRun,
    RouteAllocation,
)
from app.services.budget_service import get_route_spend_map, to_money

_CHECKPOINT_LOCKS_GUARD = threading.Lock()
_CHECKPOINT_LOCKS: dict[str, threading.Lock] = {}


def _get_checkpoint_lock(experiment_id: str) -> threading.Lock:
    with _CHECKPOINT_LOCKS_GUARD:
        lock = _CHECKPOINT_LOCKS.get(experiment_id)
        if lock is None:
            lock = threading.Lock()
            _CHECKPOINT_LOCKS[experiment_id] = lock
        return lock


def initialize_uniform_allocations(db: Session, experiment: Experiment, routes: list[InferenceRoute]) -> list[RouteAllocation]:
    if not routes:
        return []
    existing = (
        db.query(RouteAllocation)
        .filter(RouteAllocation.experiment_id == experiment.id, RouteAllocation.is_active.is_(True))
        .all()
    )
    if existing:
        return existing

    n = len(routes)
    base_pct = (Decimal("100.0000") / Decimal(n)).quantize(Decimal("0.0001"))
    allocs: list[RouteAllocation] = []
    running = Decimal("0.0000")
    for idx, route in enumerate(routes):
        pct = Decimal("100.0000") - running if idx == n - 1 else base_pct
        running += pct
        row = RouteAllocation(
            organization_id=experiment.organization_id,
            experiment_id=experiment.id,
            route_id=route.id,
            allocation_percentage=pct,
            allocation_version=experiment.allocation_version,
            is_active=True,
        )
        db.add(row)
        allocs.append(row)
    db.flush()
    return allocs


def rebalance_uniform_allocations(
    db: Session, experiment: Experiment, routes: list[InferenceRoute]
) -> list[RouteAllocation]:
    """Deactivate active allocations and distribute 100% uniformly across the provided active routes."""
    if not routes:
        return []
    db.query(RouteAllocation).filter(
        RouteAllocation.experiment_id == experiment.id,
        RouteAllocation.is_active.is_(True),
    ).update({"is_active": False}, synchronize_session=False)

    experiment.allocation_version = int(experiment.allocation_version or 1) + 1
    n = len(routes)
    base_pct = (Decimal("100.0000") / Decimal(n)).quantize(Decimal("0.0001"))
    allocs: list[RouteAllocation] = []
    running = Decimal("0.0000")
    for idx, route in enumerate(routes):
        pct = Decimal("100.0000") - running if idx == n - 1 else base_pct
        running += pct
        row = RouteAllocation(
            organization_id=experiment.organization_id,
            experiment_id=experiment.id,
            route_id=route.id,
            allocation_percentage=pct,
            allocation_version=experiment.allocation_version,
            is_active=True,
        )
        db.add(row)
        allocs.append(row)
    db.flush()
    return allocs


def get_active_allocations(db: Session, experiment_id: str) -> dict[str, float]:
    rows = (
        db.query(RouteAllocation)
        .filter(RouteAllocation.experiment_id == experiment_id, RouteAllocation.is_active.is_(True))
        .all()
    )
    return {r.route_id: float(r.allocation_percentage) for r in rows}


def _collect_candidates(db: Session, experiment: Experiment, budget: Budget) -> list[RouteCandidateMetrics]:
    routes = (
        db.query(InferenceRoute)
        .filter(InferenceRoute.experiment_id == experiment.id)
        .order_by(InferenceRoute.created_at.asc())
        .all()
    )
    active_allocs = get_active_allocations(db, experiment.id)
    states = {
        s.route_id: s
        for s in db.query(BanditState)
        .filter(BanditState.experiment_id == experiment.id, BanditState.algorithm == experiment.algorithm)
        .all()
    }
    agg_rows = (
        db.query(
            InferenceRequest.selected_route_id,
            func.avg(InferenceResult.actual_cost),
            func.avg(InferenceResult.quality_score),
        )
        .join(InferenceResult, InferenceResult.request_id == InferenceRequest.id)
        .filter(InferenceRequest.experiment_id == experiment.id)
        .group_by(InferenceRequest.selected_route_id)
        .all()
    )
    telemetry_map = {rid: (float(avg_c or 0.0), float(avg_q or 0.5)) for rid, avg_c, avg_q in agg_rows}
    spend_map = get_route_spend_map(db, experiment.id)
    caps = budget.per_route_caps or {}

    candidates: list[RouteCandidateMetrics] = []
    for route in routes:
        st = states.get(route.id)
        st_json = st.state_json if st else {}
        mean_rew = float(st_json.get("mean_estimate", 0.0))
        obs = int(st.observations if st else 0)
        est_cost = float((route.cost_parameters or {}).get("estimated_cost", 0.002))
        avg_cost, avg_quality = telemetry_map.get(route.id, (est_cost, 0.55))

        cap_val = caps.get(route.id) if route.id in caps else caps.get(route.route_key)
        cap_rem = None
        if cap_val is not None:
            cap_rem = float(max(Decimal("0"), to_money(cap_val) - spend_map.get(route.id, Decimal("0"))))

        candidates.append(
            RouteCandidateMetrics(
                route_id=route.id,
                route_key=route.route_key,
                name=route.name,
                mean_reward=mean_rew,
                observations=obs,
                avg_cost=avg_cost,
                avg_quality=avg_quality,
                current_allocation_pct=active_allocs.get(route.id, 100.0 / max(len(routes), 1)),
                available=route.availability in ("available", "degraded"),
                route_cap_remaining=cap_rem,
            )
        )
    return candidates


def run_optimization_checkpoint(
    db: Session,
    experiment_id: str,
    trigger_type: str = "observation_checkpoint",
    manual_allocations: dict[str, Decimal] | None = None,
    rollback_version: int | None = None,
    reason: str | None = None,
) -> OptimizationRun | None:
    """Atomically compute/apply new allocation version and persist rationale."""
    lock = _get_checkpoint_lock(experiment_id)
    with lock:
        exp = db.query(Experiment).filter(Experiment.id == experiment_id).first()
        budget = db.query(Budget).filter(Budget.experiment_id == experiment_id).first()
        if not exp or not budget:
            return None

        prev_allocs = get_active_allocations(db, experiment_id)
        routes = db.query(InferenceRoute).filter(InferenceRoute.experiment_id == experiment_id).all()
        if not routes:
            return None

        route_by_key = {r.route_key: r.id for r in routes}
        route_by_id = {r.id: r for r in routes}

        if rollback_version is not None:
            prior_rows = (
                db.query(RouteAllocation)
                .filter(
                    RouteAllocation.experiment_id == experiment_id,
                    RouteAllocation.allocation_version == rollback_version,
                )
                .all()
            )
            if not prior_rows:
                raise ValueError(f"Allocation version {rollback_version} not found")
            new_allocs_dec = {r.route_id: Decimal(str(r.allocation_percentage)) for r in prior_rows}
            rationale = reason or f"Rolled back route allocations to version v{rollback_version}."
            metrics = {"rollback_from_version": exp.allocation_version, "restored_version": rollback_version}
            trigger_type = "rollback"
        elif manual_allocations is not None:
            new_allocs_dec = {}
            for key_or_id, pct in manual_allocations.items():
                rid = route_by_key.get(key_or_id, key_or_id)
                if rid not in route_by_id:
                    raise ValueError(f"Unknown route identifier: {key_or_id}")
                new_allocs_dec[rid] = Decimal(str(pct)).quantize(Decimal("0.0001"))
            for rid in route_by_id:
                new_allocs_dec.setdefault(rid, Decimal("0.0000"))
            total_pct = sum(new_allocs_dec.values())
            if abs(total_pct - Decimal("100.0000")) > Decimal("0.05"):
                raise ValueError(f"Manual allocations must sum to 100%, got {total_pct}%")
            rationale = reason or "Manual allocation override applied by operator."
            metrics = {"manual_override": True}
            trigger_type = "manual"
        else:
            candidates = _collect_candidates(db, exp, budget)
            optimizer = BudgetAllocationOptimizer(
                min_exploration_pct=float(budget.min_exploration_pct),
                max_route_allocation_pct=float(budget.max_route_allocation_pct),
                max_step_delta_pct=float((exp.configuration or {}).get("max_step_delta_pct", 20.0)),
            )
            daily_rem = float(max(Decimal("0"), to_money(budget.daily_budget) - to_money(budget.daily_spent_amount) - to_money(budget.reserved_amount)))
            proposal = optimizer.compute_candidate_allocation(
                candidates=candidates,
                remaining_budget=float(budget.remaining_amount),
                daily_remaining=daily_rem,
            )
            new_allocs_dec = proposal.allocations_pct
            rationale = reason or proposal.rationale
            metrics = proposal.metrics

        new_version = exp.allocation_version + 1
        # Deactivate old active allocations and write new version atomically
        db.query(RouteAllocation).filter(
            RouteAllocation.experiment_id == experiment_id,
            RouteAllocation.is_active.is_(True),
        ).update({"is_active": False})

        for rid, pct in new_allocs_dec.items():
            db.add(
                RouteAllocation(
                    organization_id=exp.organization_id,
                    experiment_id=experiment_id,
                    route_id=rid,
                    allocation_percentage=pct,
                    allocation_version=new_version,
                    is_active=True,
                )
            )

        exp.allocation_version = new_version
        exp.last_checkpoint_obs = exp.observations_count
        exp.updated_at = datetime.now(timezone.utc)

        opt_run = OptimizationRun(
            organization_id=exp.organization_id,
            experiment_id=experiment_id,
            trigger_type=trigger_type,
            observations_processed=exp.observations_count,
            previous_allocation={route_by_id[k].route_key: v for k, v in prev_allocs.items() if k in route_by_id},
            new_allocation={route_by_id[k].route_key: float(v) for k, v in new_allocs_dec.items() if k in route_by_id},
            policy_version=exp.policy_version,
            allocation_version=new_version,
            rationale=rationale,
            metrics=metrics,
        )
        db.add(opt_run)
        db.commit()
        db.refresh(opt_run)
        return opt_run


def maybe_trigger_checkpoint(db: Session, experiment_id: str) -> OptimizationRun | None:
    exp = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    budget = db.query(Budget).filter(Budget.experiment_id == experiment_id).first()
    if not exp or not budget:
        return None
    if not exp.auto_optimize or budget.budget_mode != "automatic":
        return None

    warmup_ab = int((exp.configuration or {}).get("warmup_ab_rounds", 0)) if exp.domain == "live_ads" else 0
    if warmup_ab > 0:
        if exp.observations_count < warmup_ab:
            return None
        if exp.observations_count == warmup_ab:
            return run_optimization_checkpoint(
                db,
                experiment_id,
                trigger_type="ab_to_rl_handoff",
                reason=f"Initial A/B warmup ({warmup_ab} rounds) completed. Transitioned to live {exp.algorithm} optimization.",
            )

    obs_since = exp.observations_count - exp.last_checkpoint_obs
    if obs_since >= exp.checkpoint_interval:
        return run_optimization_checkpoint(db, experiment_id, trigger_type="observation_checkpoint")

    # Safety trigger if remaining budget drops below 15% of total
    if budget.total_budget > 0 and (budget.remaining_amount / budget.total_budget) < Decimal("0.15"):
        if obs_since >= max(5, exp.checkpoint_interval // 3):
            return run_optimization_checkpoint(db, experiment_id, trigger_type="safety_budget_trigger")

    return None
