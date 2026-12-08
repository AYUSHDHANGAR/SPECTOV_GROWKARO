from __future__ import annotations

import asyncio
import random
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.orm import (
    Experiment,
    FeedbackEvent,
    InferenceRequest,
    InferenceResult,
    InferenceRoute,
    LiveCtrAutomationEvent,
)
from app.services.allocation_service import get_active_allocations, run_optimization_checkpoint
from app.services.online_learning_service import record_feedback_and_update_policy
from app.services.routing_service import handle_live_inference_request

_ACTIVE_STREAMS: dict[str, asyncio.Task] = {}
_STREAM_STATS: dict[str, dict[str, Any]] = {}

_INFERENCE_SCENARIOS: list[dict[str, Any]] = [
    {
        "prompt": "What is HTTP status code 200?",
        "context": {"domain": "general", "complexity_estimate": 0.18, "requires_retrieval": False},
        "modalities": [],
        "risk_level": "low",
        "confidence_threshold": 0.70,
        "max_escalations": 1,
    },
    {
        "prompt": "According to policy guidelines, calculate (120 * 0.45) + 18 for SLA latency budget.",
        "context": {"domain": "knowledge", "complexity_estimate": 0.55, "requires_retrieval": True},
        "modalities": [],
        "risk_level": "medium",
        "confidence_threshold": 0.75,
        "max_escalations": 1,
    },
    {
        "prompt": "According to policy guidelines, audit financial chart anomaly and verify safety for spend=100 revenue=300.",
        "context": {"domain": "analysis", "complexity_estimate": 0.88, "requires_retrieval": True},
        "modalities": ["vision"],
        "risk_level": "high",
        "confidence_threshold": 0.82,
        "max_escalations": 1,
    },
    {
        "prompt": "Verify anomalous multi-hop routing drift in production telemetry.",
        "context": {"domain": "general", "complexity_estimate": 0.22, "requires_retrieval": False},
        "modalities": [],
        "risk_level": "low",
        "confidence_threshold": 0.96,
        "max_escalations": 2,
    },
]

_AD_SCENARIOS = [
    ("Serve summer sale high-intent search campaign impression", {"domain": "finance", "complexity_estimate": 0.84}),
    ("Deliver short-form video hook ad to mobile Reels user", {"domain": "ecommerce", "complexity_estimate": 0.56}),
    ("Show carousel retargeting creative for active shoppers", {"domain": "advertising", "complexity_estimate": 0.44}),
    ("Place lightweight native discovery ad on content blog", {"domain": "general", "complexity_estimate": 0.26}),
]

_AD_CHANNEL_TRUE_CTR = {
    "ad-search-intent": 0.36,
    "ad-meta-reels": 0.29,
    "ad-ig-carousel": 0.21,
    "ad-native-fallback": 0.09,
}


def run_ctr_optimization_sweep(
    db: Session,
    experiment_id: str,
    trigger_type: str = "live_ctr_sweep",
) -> dict[str, Any]:
    """Evaluate live observed CTR / win-rate per route, trigger allocation optimization, and log event."""
    exp = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not exp:
        return {"status": "experiment_not_found"}

    routes = db.query(InferenceRoute).filter(InferenceRoute.experiment_id == experiment_id).all()
    if not routes:
        return {"status": "no_routes"}

    route_stats: list[dict[str, Any]] = []
    for route in routes:
        reqs = (
            db.query(InferenceRequest.id)
            .filter(
                InferenceRequest.experiment_id == experiment_id,
                InferenceRequest.selected_route_id == route.id,
            )
            .all()
        )
        req_ids = [r[0] for r in reqs]
        total = len(req_ids)
        positive = 0
        if req_ids:
            if exp.domain == "live_ads":
                fb_rows = (
                    db.query(FeedbackEvent)
                    .filter(
                        FeedbackEvent.experiment_id == experiment_id,
                        FeedbackEvent.request_id.in_(req_ids),
                    )
                    .all()
                )
                clicked_reqs = {
                    f.request_id
                    for f in fb_rows
                    if (f.event_metadata or {}).get("clicked") is True or float(f.reward) >= 0.45
                }
                positive = len(clicked_reqs)
                if positive == 0 and not fb_rows:
                    positive = (
                        db.query(InferenceResult)
                        .filter(
                            InferenceResult.request_id.in_(req_ids),
                            InferenceResult.quality_score >= Decimal("0.72"),
                        )
                        .count()
                    )
            else:
                positive = (
                    db.query(InferenceResult)
                    .filter(
                        InferenceResult.request_id.in_(req_ids),
                        InferenceResult.success.is_(True),
                        InferenceResult.quality_score >= Decimal("0.70"),
                    )
                    .count()
                )
        ctr_pct = round((positive / max(total, 1)) * 100.0, 2) if total else 0.0
        route_stats.append(
            {
                "route_key": route.route_key,
                "name": route.name,
                "requests": total,
                "positive_events": positive,
                "live_ctr_pct": ctr_pct,
            }
        )

    route_stats.sort(key=lambda x: (x["live_ctr_pct"], x["requests"]), reverse=True)
    leader = route_stats[0]
    avg_ctr = sum(r["live_ctr_pct"] for r in route_stats) / max(len(route_stats), 1)
    lift_pct = round(((leader["live_ctr_pct"] - avg_ctr) / max(avg_ctr, 0.01)) * 100.0, 2) if avg_ctr > 0 else 0.0

    reason = (
        f"Live CTR automation sweep: '{leader['route_key']}' leads at {leader['live_ctr_pct']:.2f}% "
        f"(+{lift_pct:.1f}% vs equal baseline). Updated allocations via guardrailed optimizer."
    )
    opt_run = run_optimization_checkpoint(
        db=db,
        experiment_id=experiment_id,
        trigger_type="observation_checkpoint",
        reason=reason,
    )
    active_allocs = get_active_allocations(db, experiment_id)
    route_id_to_key = {r.id: r.route_key for r in routes}
    budget_snapshot = {
        route_id_to_key.get(rid, rid): round(pct, 2)
        for rid, pct in active_allocs.items()
    }

    event = LiveCtrAutomationEvent(
        organization_id=exp.organization_id,
        experiment_id=exp.id,
        trigger_type=trigger_type,
        winning_route_key=leader["route_key"],
        winning_ctr_or_quality=Decimal(str(round(leader["live_ctr_pct"], 4))),
        ctr_lift_pct=Decimal(str(lift_pct)),
        action_taken=reason,
        budget_snapshot=budget_snapshot,
    )
    db.add(event)
    db.commit()
    db.refresh(event)

    return {
        "event_id": event.id,
        "experiment_id": exp.id,
        "trigger_type": trigger_type,
        "winning_route_key": leader["route_key"],
        "winning_ctr_pct": leader["live_ctr_pct"],
        "ctr_lift_pct": lift_pct,
        "allocation_version": opt_run.allocation_version if opt_run else exp.allocation_version,
        "budget_snapshot": budget_snapshot,
        "route_ctr_breakdown": route_stats,
        "action_taken": reason,
        "created_at": event.created_at.isoformat(),
    }


async def _stream_worker(experiment_id: str, interval_seconds: float, max_steps: int) -> None:
    rng = random.Random(42)
    try:
        for step in range(1, max_steps + 1):
            with SessionLocal() as db:
                exp = db.query(Experiment).filter(Experiment.id == experiment_id).first()
                if not exp or exp.status != "running":
                    break

                if exp.domain == "live_ads":
                    prompt, ctx = rng.choice(_AD_SCENARIOS)
                    result = await handle_live_inference_request(
                        db=db,
                        experiment=exp,
                        prompt=prompt,
                        context=ctx,
                        auto_feedback=False,
                    )
                    route_key = result["selected_route"]["route_key"]
                    route_cfg = result["selected_route"].get("configuration") or {}
                    default_sim = min(0.55, max(0.06, float(route_cfg.get("expected_ctr", 0.04)) * 3.2))
                    true_p = float(route_cfg.get("simulated_ctr", _AD_CHANNEL_TRUE_CTR.get(route_key, default_sim)))
                    clicked = rng.random() < true_p
                    inf_req = db.query(InferenceRequest).filter(InferenceRequest.id == result["request_id"]).first()
                    if inf_req:
                        record_feedback_and_update_policy(
                            db=db,
                            experiment=exp,
                            inf_request=inf_req,
                            reward_value=0.92 if clicked else -0.05,
                            event_type="ad_click",
                            source="live_ctr_simulator",
                            idempotency_key=f"auto-ctr:{inf_req.id}",
                            quality_score=0.95 if clicked else 0.42,
                            metadata={"clicked": clicked, "true_ctr": true_p},
                        )
                else:
                    scen = _INFERENCE_SCENARIOS[(step - 1) % len(_INFERENCE_SCENARIOS)]
                    result = await handle_live_inference_request(
                        db=db,
                        experiment=exp,
                        prompt=scen["prompt"],
                        context=scen["context"],
                        auto_feedback=True,
                        modalities=scen["modalities"],
                        risk_level=scen["risk_level"],
                        confidence_threshold=scen["confidence_threshold"],
                        max_escalations=scen["max_escalations"],
                        enable_dynamic_graph=True,
                    )

                sweep_summary = None
                if step % 5 == 0:
                    sweep_summary = run_ctr_optimization_sweep(
                        db=db,
                        experiment_id=experiment_id,
                        trigger_type="auto_stream_ctr_sweep",
                    )

                _STREAM_STATS[experiment_id] = {
                    "running": True,
                    "steps_completed": step,
                    "max_steps": max_steps,
                    "last_request_id": result["request_id"],
                    "last_route": result["selected_route"]["route_key"],
                    "remaining_budget": result["remaining_budget"],
                    "last_sweep_winner": sweep_summary.get("winning_route_key") if sweep_summary else _STREAM_STATS.get(experiment_id, {}).get("last_sweep_winner"),
                }
            await asyncio.sleep(interval_seconds)
    except asyncio.CancelledError:
        pass
    finally:
        stat = _STREAM_STATS.get(experiment_id, {})
        stat["running"] = False
        _STREAM_STATS[experiment_id] = stat
        _ACTIVE_STREAMS.pop(experiment_id, None)


def start_auto_stream(experiment_id: str, interval_seconds: float = 1.5, max_steps: int = 100) -> dict[str, Any]:
    existing = _ACTIVE_STREAMS.get(experiment_id)
    if existing and not existing.done():
        return {"status": "already_running", **_STREAM_STATS.get(experiment_id, {})}

    _STREAM_STATS[experiment_id] = {"running": True, "steps_completed": 0, "max_steps": max_steps}
    task = asyncio.create_task(_stream_worker(experiment_id, interval_seconds, max_steps))
    _ACTIVE_STREAMS[experiment_id] = task
    return {
        "status": "started",
        "experiment_id": experiment_id,
        "interval_seconds": interval_seconds,
        "max_steps": max_steps,
    }


def stop_auto_stream(experiment_id: str) -> dict[str, Any]:
    task = _ACTIVE_STREAMS.pop(experiment_id, None)
    if task and not task.done():
        task.cancel()
    stat = _STREAM_STATS.get(experiment_id, {})
    stat["running"] = False
    _STREAM_STATS[experiment_id] = stat
    return {"status": "stopped", "experiment_id": experiment_id, **stat}


def get_stream_status(experiment_id: str) -> dict[str, Any]:
    task = _ACTIVE_STREAMS.get(experiment_id)
    running = bool(task and not task.done())
    return {"experiment_id": experiment_id, "running": running, **_STREAM_STATS.get(experiment_id, {})}


async def stop_all_streams() -> None:
    for exp_id in list(_ACTIVE_STREAMS.keys()):
        stop_auto_stream(exp_id)
