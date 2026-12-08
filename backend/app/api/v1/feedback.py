from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies import ActorContext, get_actor_context
from app.models.orm import Experiment, InferenceRequest, InferenceResult
from app.schemas.api import FeedbackCreateRequest
from app.services.online_learning_service import record_feedback_and_update_policy
from app.services.reward_service import evaluate_and_compute_reward

router = APIRouter()


@router.post("/inference/{request_id}/feedback")
def submit_feedback(
    request_id: str,
    payload: FeedbackCreateRequest,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    inf_req = (
        db.query(InferenceRequest)
        .filter(
            InferenceRequest.id == request_id,
            InferenceRequest.organization_id == actor.organization.id,
        )
        .first()
    )
    if not inf_req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inference request not found")

    exp = db.query(Experiment).filter(Experiment.id == inf_req.experiment_id).first()
    res = db.query(InferenceResult).filter(InferenceResult.request_id == inf_req.id).first()
    if not exp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experiment not found")

    # Derive quality & reward cleanly
    quality_val = payload.quality_score
    if quality_val is None and payload.converted is not None:
        quality_val = 0.95 if payload.converted else (0.65 if payload.clicked else 0.25)
    elif quality_val is None and payload.clicked is not None:
        quality_val = 0.85 if payload.clicked else 0.20

    if payload.reward is not None:
        reward_val = float(payload.reward)
    elif quality_val is not None and res is not None:
        breakdown = evaluate_and_compute_reward(
            experiment_config=exp.configuration,
            quality_score=quality_val,
            latency_ms=float(res.latency_ms),
            actual_cost=float(res.actual_cost),
            success=res.success,
        )
        reward_val = breakdown.total_reward
    else:
        reward_val = float(res.reward) if res else 0.5

    merged_meta = dict(payload.metadata or {})
    if payload.clicked is not None:
        merged_meta["clicked"] = payload.clicked
    if payload.converted is not None:
        merged_meta["converted"] = payload.converted

    fb, dedup, opt_info = record_feedback_and_update_policy(
        db=db,
        experiment=exp,
        inf_request=inf_req,
        reward_value=reward_val,
        event_type=payload.event_type,
        source=payload.source,
        idempotency_key=payload.idempotency_key,
        quality_score=quality_val,
        metadata=merged_meta,
    )

    return {
        "feedback_id": fb.id,
        "request_id": inf_req.id,
        "experiment_id": exp.id,
        "deduplicated": dedup,
        "reward": float(fb.reward),
        "quality_score": float(fb.quality_score) if fb.quality_score is not None else None,
        "online_learning": opt_info,
    }
