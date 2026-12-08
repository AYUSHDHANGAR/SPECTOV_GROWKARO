from __future__ import annotations

from decimal import Decimal
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.orm import (
    BanditState,
    Budget,
    BudgetLedger,
    Experiment,
    FeedbackEvent,
    GraphExecutionTrace,
    InferenceRequest,
    InferenceResult,
    InferenceRoute,
    LiveCtrAutomationEvent,
    OptimizationRun,
    RouteAllocation,
)
from app.services.budget_service import serialize_budget


def build_experiment_analytics(db: Session, experiment: Experiment) -> dict[str, Any]:
    routes = (
        db.query(InferenceRoute)
        .filter(InferenceRoute.experiment_id == experiment.id)
        .order_by(InferenceRoute.created_at.asc())
        .all()
    )
    route_map = {r.id: r for r in routes}

    alloc_rows = (
        db.query(RouteAllocation)
        .filter(RouteAllocation.experiment_id == experiment.id, RouteAllocation.is_active.is_(True))
        .all()
    )
    alloc_map = {a.route_id: float(a.allocation_percentage) for a in alloc_rows}

    bandit_rows = (
        db.query(BanditState)
        .filter(BanditState.experiment_id == experiment.id, BanditState.algorithm == experiment.algorithm)
        .all()
    )
    bandit_map = {b.route_id: b for b in bandit_rows}

    # Route-level aggregations from actual persisted results
    route_stats_rows = (
        db.query(
            InferenceRequest.selected_route_id,
            func.count(InferenceRequest.id),
            func.avg(InferenceResult.quality_score),
            func.avg(InferenceResult.latency_ms),
            func.sum(InferenceResult.actual_cost),
            func.avg(InferenceResult.reward),
            func.sum(InferenceResult.reward),
        )
        .join(InferenceResult, InferenceResult.request_id == InferenceRequest.id)
        .filter(InferenceRequest.experiment_id == experiment.id)
        .group_by(InferenceRequest.selected_route_id)
        .all()
    )
    failure_rows = (
        db.query(InferenceRequest.selected_route_id, func.count(InferenceRequest.id))
        .join(InferenceResult, InferenceResult.request_id == InferenceRequest.id)
        .filter(InferenceRequest.experiment_id == experiment.id, InferenceResult.success.is_(False))
        .group_by(InferenceRequest.selected_route_id)
        .all()
    )
    failure_map = {rid: int(cnt) for rid, cnt in failure_rows}

    stats_by_route: dict[str, dict[str, Any]] = {}
    total_requests = 0
    total_cost = 0.0
    weighted_quality = 0.0
    weighted_latency = 0.0
    total_failures = 0
    total_reward = 0.0

    for rid, cnt, avg_q, avg_l, sum_c, avg_r, sum_r in route_stats_rows:
        c = int(cnt or 0)
        q = float(avg_q or 0.0)
        l = float(avg_l or 0.0)
        sc = float(sum_c or 0.0)
        ar = float(avg_r or 0.0)
        sr = float(sum_r or 0.0)
        fails = failure_map.get(rid, 0)
        stats_by_route[rid] = {
            "requests": c,
            "avg_quality": round(q, 4),
            "avg_latency_ms": round(l, 2),
            "total_cost": round(sc, 6),
            "avg_cost": round(sc / max(c, 1), 6),
            "avg_reward": round(ar, 4),
            "total_reward": round(sr, 4),
            "failures": fails,
            "failure_rate": round(fails / max(c, 1), 4),
        }
        total_requests += c
        total_cost += sc
        weighted_quality += q * c
        weighted_latency += l * c
        total_failures += fails
        total_reward += sr

    route_analytics: list[dict[str, Any]] = []
    for route in routes:
        st = stats_by_route.get(
            route.id,
            {
                "requests": 0,
                "avg_quality": 0.0,
                "avg_latency_ms": 0.0,
                "total_cost": 0.0,
                "avg_cost": float((route.cost_parameters or {}).get("estimated_cost", 0.0)),
                "avg_reward": 0.0,
                "total_reward": 0.0,
                "failures": 0,
                "failure_rate": 0.0,
            },
        )
        req_count = st["requests"]
        clicks = 0
        live_ctr_pct = round(st["avg_quality"] * 100.0, 2) if req_count else 0.0
        if req_count and experiment.domain == "live_ads":
            route_req_ids = [
                row[0]
                for row in db.query(InferenceRequest.id)
                .filter(
                    InferenceRequest.experiment_id == experiment.id,
                    InferenceRequest.selected_route_id == route.id,
                )
                .all()
            ]
            if route_req_ids:
                fb_rows = (
                    db.query(FeedbackEvent)
                    .filter(
                        FeedbackEvent.experiment_id == experiment.id,
                        FeedbackEvent.request_id.in_(route_req_ids),
                    )
                    .all()
                )
                clicks = len(
                    {
                        f.request_id
                        for f in fb_rows
                        if (f.event_metadata or {}).get("clicked") is True
                        or (
                            (f.event_metadata or {}).get("clicked") is None
                            and float(f.reward) >= 0.45
                        )
                    }
                )
                live_ctr_pct = round((clicks / max(len(route_req_ids), 1)) * 100.0, 2)
            else:
                live_ctr_pct = 0.0

        bs = bandit_map.get(route.id)
        bs_json = bs.state_json if bs else {}
        route_analytics.append(
            {
                "route_id": route.id,
                "route_key": route.route_key,
                "name": route.name,
                "provider": route.provider,
                "model": route.model,
                "route_type": route.route_type,
                "availability": route.availability,
                "is_fallback": route.is_fallback,
                "configuration": route.configuration or {},
                "cost_parameters": route.cost_parameters or {},
                "allocation_pct": alloc_map.get(route.id, 0.0),
                "traffic_share_pct": round(st["requests"] / max(total_requests, 1) * 100.0, 2) if total_requests else 0.0,
                "clicks": clicks,
                "live_ctr_pct": live_ctr_pct,
                "bandit_observations": int(bs.observations if bs else 0),
                "bandit_mean_estimate": round(float(bs_json.get("mean_estimate", 0.0)), 4),
                "bandit_state_summary": {
                    k: v
                    for k, v in bs_json.items()
                    if k in ("kind", "alpha", "beta", "mean_estimate", "uncertainty", "observations", "cumulative_reward", "exploration_coeff")
                },
                **st,
            }
        )

    # Time-series reward & cumulative regret curve from persisted requests
    recent_joined = (
        db.query(InferenceRequest, InferenceResult)
        .join(InferenceResult, InferenceResult.request_id == InferenceRequest.id)
        .filter(InferenceRequest.experiment_id == experiment.id)
        .order_by(InferenceRequest.created_at.asc())
        .all()
    )
    best_route_mean = max((r["avg_reward"] for r in route_analytics if r["requests"] > 0), default=0.0)
    cum_reward = 0.0
    cum_regret = 0.0
    history_series: list[dict[str, Any]] = []
    step = max(1, len(recent_joined) // 60)
    for idx, (req, res) in enumerate(recent_joined, start=1):
        r_val = float(res.reward)
        cum_reward += r_val
        cum_regret += max(0.0, best_route_mean - r_val)
        if idx == 1 or idx % step == 0 or idx == len(recent_joined):
            r_obj = route_map.get(req.selected_route_id)
            history_series.append(
                {
                    "step": idx,
                    "route_key": r_obj.route_key if r_obj else req.selected_route_id,
                    "reward": round(r_val, 4),
                    "cumulative_reward": round(cum_reward, 4),
                    "cumulative_regret": round(cum_regret, 4),
                    "quality": round(float(res.quality_score), 4),
                    "cost": round(float(res.actual_cost), 6),
                    "latency_ms": round(float(res.latency_ms), 2),
                }
            )

    recent_decisions = [
        {
            "request_id": req.id,
            "route_key": route_map[req.selected_route_id].route_key if req.selected_route_id in route_map else req.selected_route_id,
            "route_name": route_map[req.selected_route_id].name if req.selected_route_id in route_map else "",
            "execution_mode": req.execution_mode,
            "request_status": req.request_status,
            "policy_version": req.policy_version,
            "allocation_version": req.allocation_version,
            "quality_score": float(res.quality_score),
            "quality_source": res.quality_source,
            "latency_ms": float(res.latency_ms),
            "actual_cost": float(res.actual_cost),
            "reward": float(res.reward),
            "success": res.success,
            "created_at": req.created_at.isoformat(),
        }
        for req, res in reversed(recent_joined[-20:])
    ]

    # Exploration vs exploitation share
    leader_route_id = max(route_analytics, key=lambda x: x["requests"])["route_id"] if total_requests else None
    leader_reqs = next((r["requests"] for r in route_analytics if r["route_id"] == leader_route_id), 0)
    exploitation_ratio = leader_reqs / max(total_requests, 1) if total_requests else 0.0
    exploration_ratio = 1.0 - exploitation_ratio if total_requests else 0.0

    budget = db.query(Budget).filter(Budget.experiment_id == experiment.id).first()
    opt_runs = (
        db.query(OptimizationRun)
        .filter(OptimizationRun.experiment_id == experiment.id)
        .order_by(OptimizationRun.created_at.desc())
        .limit(20)
        .all()
    )
    graph_traces = (
        db.query(GraphExecutionTrace)
        .filter(GraphExecutionTrace.experiment_id == experiment.id)
        .order_by(GraphExecutionTrace.created_at.desc())
        .limit(15)
        .all()
    )
    all_traces_count = (
        db.query(func.count(GraphExecutionTrace.id))
        .filter(GraphExecutionTrace.experiment_id == experiment.id)
        .scalar()
        or 0
    )
    escalated_traces_count = (
        db.query(func.count(GraphExecutionTrace.id))
        .filter(
            GraphExecutionTrace.experiment_id == experiment.id,
            GraphExecutionTrace.escalations_count > 0,
        )
        .scalar()
        or 0
    )
    ctr_events = (
        db.query(LiveCtrAutomationEvent)
        .filter(LiveCtrAutomationEvent.experiment_id == experiment.id)
        .order_by(LiveCtrAutomationEvent.created_at.desc())
        .limit(15)
        .all()
    )

    return {
        "experiment": {
            "id": experiment.id,
            "name": experiment.name,
            "domain": experiment.domain,
            "mode": experiment.mode,
            "algorithm": experiment.algorithm,
            "status": experiment.status,
            "policy_version": experiment.policy_version,
            "allocation_version": experiment.allocation_version,
            "observations_count": experiment.observations_count,
            "checkpoint_interval": experiment.checkpoint_interval,
            "auto_optimize": experiment.auto_optimize,
            "configuration": experiment.configuration or {},
        },
        "summary": {
            "total_requests": total_requests,
            "avg_quality": round(weighted_quality / max(total_requests, 1), 4),
            "avg_latency_ms": round(weighted_latency / max(total_requests, 1), 2),
            "total_cost": round(total_cost, 6),
            "failure_rate": round(total_failures / max(total_requests, 1), 4),
            "cumulative_reward": round(total_reward, 4),
            "cumulative_regret": round(cum_regret, 4),
            "exploration_ratio": round(exploration_ratio, 4),
            "exploitation_ratio": round(exploitation_ratio, 4),
            "graph_traces_count": int(all_traces_count),
            "graph_escalations_count": int(escalated_traces_count),
            "graph_early_stop_pct": round(
                ((all_traces_count - escalated_traces_count) / max(all_traces_count, 1)) * 100.0,
                2,
            )
            if all_traces_count
            else 0.0,
        },
        "budget": serialize_budget(db, budget) if budget else None,
        "routes": route_analytics,
        "history_series": history_series,
        "recent_decisions": recent_decisions,
        "graph_traces": [
            {
                "id": gt.id,
                "request_id": gt.request_id,
                "tier": gt.tier,
                "complexity_score": float(gt.complexity_score),
                "primary_model_tier": gt.primary_model_tier,
                "confidence_score": float(gt.confidence_score),
                "confidence_threshold": float(gt.confidence_threshold),
                "escalations_count": gt.escalations_count,
                "termination_reason": gt.termination_reason,
                "planned_nodes": gt.planned_nodes,
                "execution_trace": gt.execution_trace,
                "total_latency_ms": float(gt.total_latency_ms),
                "total_cost": float(gt.total_cost),
                "created_at": gt.created_at.isoformat(),
            }
            for gt in graph_traces
        ],
        "ctr_automation_events": [
            {
                "id": ev.id,
                "trigger_type": ev.trigger_type,
                "winning_route_key": ev.winning_route_key,
                "winning_ctr_or_quality": float(ev.winning_ctr_or_quality),
                "ctr_lift_pct": float(ev.ctr_lift_pct),
                "action_taken": ev.action_taken,
                "budget_snapshot": ev.budget_snapshot,
                "created_at": ev.created_at.isoformat(),
            }
            for ev in ctr_events
        ],
        "optimization_runs": [
            {
                "id": run.id,
                "trigger_type": run.trigger_type,
                "observations_processed": run.observations_processed,
                "previous_allocation": run.previous_allocation,
                "new_allocation": run.new_allocation,
                "policy_version": run.policy_version,
                "allocation_version": run.allocation_version,
                "rationale": run.rationale,
                "metrics": run.metrics,
                "created_at": run.created_at.isoformat(),
            }
            for run in opt_runs
        ],
    }


def get_organization_overview(db: Session, organization_id: str) -> dict[str, Any]:
    exps = db.query(Experiment).filter(Experiment.organization_id == organization_id).all()
    active_exps = [e for e in exps if e.status == "running"]
    total_reqs = (
        db.query(func.count(InferenceRequest.id))
        .filter(InferenceRequest.organization_id == organization_id)
        .scalar()
        or 0
    )
    agg = (
        db.query(
            func.sum(InferenceResult.actual_cost),
            func.avg(InferenceResult.latency_ms),
            func.avg(InferenceResult.quality_score),
            func.sum(InferenceResult.reward),
        )
        .filter(InferenceResult.organization_id == organization_id)
        .first()
    )
    budgets = db.query(Budget).filter(Budget.organization_id == organization_id).all()
    total_budget = sum(float(b.total_budget) for b in budgets)
    remaining_budget = sum(float(b.remaining_amount) for b in budgets)
    spent_budget = sum(float(b.spent_amount) for b in budgets)

    recent_ledger = (
        db.query(BudgetLedger)
        .filter(BudgetLedger.organization_id == organization_id)
        .order_by(BudgetLedger.created_at.desc())
        .limit(15)
        .all()
    )

    return {
        "total_experiments": len(exps),
        "active_experiments": len(active_exps),
        "online_requests": int(total_reqs),
        "total_budget": round(total_budget, 4),
        "spent_budget": round(spent_budget, 4),
        "remaining_budget": round(remaining_budget, 4),
        "total_inference_cost": round(float(agg[0] or 0.0), 6) if agg else 0.0,
        "avg_latency_ms": round(float(agg[1] or 0.0), 2) if agg else 0.0,
        "avg_quality_score": round(float(agg[2] or 0.0), 4) if agg else 0.0,
        "total_reward": round(float(agg[3] or 0.0), 4) if agg else 0.0,
        "recent_ledger": [
            {
                "id": entry.id,
                "experiment_id": entry.experiment_id,
                "transaction_type": entry.transaction_type,
                "amount": float(entry.amount),
                "balance_after": float(entry.balance_after),
                "created_at": entry.created_at.isoformat(),
            }
            for entry in recent_ledger
        ],
    }
