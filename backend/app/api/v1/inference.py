from __future__ import annotations

import random
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.v1.experiments import get_org_experiment
from app.db.session import get_db
from app.dependencies import ActorContext, get_actor_context
from app.models.orm import InferenceRequest, InferenceResult, InferenceRoute
from app.schemas.api import AutoStreamRequest, InferenceQueryRequest
from app.services.auto_stream_service import (
    _AD_CHANNEL_TRUE_CTR,
    get_stream_status,
    run_ctr_optimization_sweep,
    start_auto_stream,
    stop_auto_stream,
)
from app.services.online_learning_service import record_feedback_and_update_policy
from app.services.routing_service import handle_live_inference_request

router = APIRouter()


@router.post("/inference")
async def run_inference(
    payload: InferenceQueryRequest,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    exp = get_org_experiment(db, actor.organization.id, payload.experiment_id)
    return await handle_live_inference_request(
        db=db,
        experiment=exp,
        prompt=payload.prompt,
        context=payload.context,
        reference_answer=payload.reference_answer,
        preferred_route_key=payload.preferred_route_key,
        auto_feedback=payload.auto_feedback,
        modalities=payload.modalities,
        risk_level=payload.risk_level,
        confidence_threshold=payload.confidence_threshold,
        max_escalations=payload.max_escalations,
        enable_dynamic_graph=payload.enable_dynamic_graph,
    )


@router.get("/inference/{request_id}")
def get_inference_request(
    request_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    req = (
        db.query(InferenceRequest)
        .filter(
            InferenceRequest.id == request_id,
            InferenceRequest.organization_id == actor.organization.id,
        )
        .first()
    )
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inference request not found")

    res = db.query(InferenceResult).filter(InferenceResult.request_id == req.id).first()
    route = db.query(InferenceRoute).filter(InferenceRoute.id == req.selected_route_id).first()

    return {
        "request_id": req.id,
        "experiment_id": req.experiment_id,
        "execution_mode": req.execution_mode,
        "request_status": req.request_status,
        "policy_version": req.policy_version,
        "allocation_version": req.allocation_version,
        "selection_reason": req.selection_reason,
        "query_context": req.query_context,
        "selected_route": {
            "id": route.id,
            "route_key": route.route_key,
            "name": route.name,
            "route_type": route.route_type,
        }
        if route
        else None,
        "result": {
            "quality_score": float(res.quality_score),
            "quality_source": res.quality_source,
            "latency_ms": float(res.latency_ms),
            "token_usage": res.token_usage,
            "actual_cost": float(res.actual_cost),
            "success": res.success,
            "reward": float(res.reward),
            "reward_components": res.reward_components,
            "response_metadata": res.response_metadata,
        }
        if res
        else None,
        "created_at": req.created_at.isoformat(),
    }


@router.post("/experiments/{experiment_id}/auto-stream/start")
async def start_experiment_auto_stream(
    experiment_id: str,
    payload: AutoStreamRequest,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    if exp.status != "running":
        exp.status = "running"
        db.commit()
    return start_auto_stream(exp.id, payload.interval_seconds, payload.max_steps)


@router.post("/experiments/{experiment_id}/auto-stream/stop")
async def stop_experiment_auto_stream(
    experiment_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    return stop_auto_stream(exp.id)


@router.get("/experiments/{experiment_id}/auto-stream/status")
async def get_experiment_auto_stream_status(
    experiment_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    return get_stream_status(exp.id)


@router.post("/experiments/{experiment_id}/automation/ctr-sweep")
def trigger_experiment_ctr_sweep(
    experiment_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    return run_ctr_optimization_sweep(db=db, experiment_id=exp.id, trigger_type="manual_ctr_sweep")


@router.post("/experiments/{experiment_id}/simulate-visitors")
async def simulate_live_visitors(
    experiment_id: str,
    count: int = Query(default=25, ge=1, le=250),
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Run a realistic batch of N live visitor impressions, click feedback, A/B->RL transitions, and budget sweeps."""
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    if exp.status != "running":
        exp.status = "running"
        db.commit()

    rng = random.Random()
    clicks_count = 0
    last_result: dict[str, Any] | None = None
    last_sweep: dict[str, Any] | None = None

    for step in range(1, count + 1):
        seg_intent = round(rng.choice([0.85, 0.55, 0.65, 0.78]), 2)
        res = await handle_live_inference_request(
            db=db,
            experiment=exp,
            prompt=f"GrowKaro live feed visitor #{step}",
            context={"domain": "ecommerce", "complexity_estimate": seg_intent},
            auto_feedback=False,
            enable_dynamic_graph=False,
        )
        last_result = res
        route_key = res["selected_route"]["route_key"]
        cfg = res["selected_route"].get("configuration") or {}
        default_sim = min(0.50, max(0.08, float(cfg.get("expected_ctr", 0.04)) * 3.5))
        true_p = float(cfg.get("simulated_ctr", _AD_CHANNEL_TRUE_CTR.get(route_key, default_sim)))
        did_click = rng.random() < true_p
        if did_click:
            clicks_count += 1

        inf_req = db.query(InferenceRequest).filter(InferenceRequest.id == res["request_id"]).first()
        if inf_req:
            record_feedback_and_update_policy(
                db=db,
                experiment=exp,
                inf_request=inf_req,
                reward_value=0.95 if did_click else -0.05,
                event_type="ad_click" if did_click else "user_rating",
                source="live_visitor_simulator",
                idempotency_key=f"sim-{inf_req.id}",
                quality_score=0.95 if did_click else 0.18,
                metadata={"clicked": did_click, "converted": did_click, "sim_step": step},
            )
            db.refresh(exp)

        if step == count or (count >= 25 and step % 15 == 0):
            last_sweep = run_ctr_optimization_sweep(
                db=db,
                experiment_id=exp.id,
                trigger_type="batch_ctr_sweep",
            )
            db.refresh(exp)

    return {
        "experiment_id": exp.id,
        "simulated_visitors": count,
        "clicks": clicks_count,
        "simulated_ctr_pct": round((clicks_count / max(count, 1)) * 100.0, 2),
        "observations_count": exp.observations_count,
        "allocation_version": exp.allocation_version,
        "last_served": last_result,
        "sweep": last_sweep,
    }
