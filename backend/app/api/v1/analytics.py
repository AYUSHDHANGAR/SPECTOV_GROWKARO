from __future__ import annotations

import asyncio
import json
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.v1.experiments import get_org_experiment
from app.db.session import SessionLocal, get_db
from app.dependencies import ActorContext, get_actor_context
from app.models.orm import OptimizationRun
from app.services.analytics_service import build_experiment_analytics

router = APIRouter()


@router.get("/experiments/{experiment_id}/analytics")
def get_experiment_analytics(
    experiment_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    return build_experiment_analytics(db, exp)


@router.get("/experiments/{experiment_id}/metrics")
def get_experiment_metrics(
    experiment_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    full = build_experiment_analytics(db, exp)
    return {
        "experiment": full["experiment"],
        "summary": full["summary"],
        "budget": full["budget"],
    }


@router.get("/experiments/{experiment_id}/optimization-runs")
def get_optimization_runs(
    experiment_id: str,
    limit: int = Query(default=30, ge=1, le=200),
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    runs = (
        db.query(OptimizationRun)
        .filter(OptimizationRun.experiment_id == exp.id)
        .order_by(OptimizationRun.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": r.id,
            "trigger_type": r.trigger_type,
            "observations_processed": r.observations_processed,
            "previous_allocation": r.previous_allocation,
            "new_allocation": r.new_allocation,
            "policy_version": r.policy_version,
            "allocation_version": r.allocation_version,
            "rationale": r.rationale,
            "metrics": r.metrics,
            "created_at": r.created_at.isoformat(),
        }
        for r in runs
    ]


@router.get("/experiments/{experiment_id}/stream")
async def stream_experiment_updates(
    experiment_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """Controlled Server-Sent Events fallback when Supabase Realtime is not configured."""
    get_org_experiment(db, actor.organization.id, experiment_id)
    org_id = actor.organization.id

    async def _event_gen():
        for _ in range(30):
            with SessionLocal() as session:
                exp = get_org_experiment(session, org_id, experiment_id)
                payload = build_experiment_analytics(session, exp)
                yield f"data: {json.dumps(payload)}\n\n"
            await asyncio.sleep(2.0)

    return StreamingResponse(_event_gen(), media_type="text/event-stream")
