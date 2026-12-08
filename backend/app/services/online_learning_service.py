from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.ml.policy_registry import OnlinePolicyRegistry
from app.models.orm import (
    BanditState,
    Experiment,
    FeedbackEvent,
    InferenceRequest,
    InferenceResult,
    InferenceRoute,
)
from app.services.allocation_service import maybe_trigger_checkpoint


def ensure_bandit_states(
    db: Session,
    experiment: Experiment,
    routes: list[InferenceRoute],
) -> dict[str, BanditState]:
    """Load persisted bandit states for this experiment or initialize missing routes."""
    policy = OnlinePolicyRegistry(experiment.algorithm, (experiment.configuration or {}).get("policy_params"))
    existing = {
        s.route_id: s
        for s in db.query(BanditState)
        .filter(
            BanditState.experiment_id == experiment.id,
            BanditState.algorithm == experiment.algorithm,
        )
        .all()
    }
    created = False
    for route in routes:
        if route.id not in existing:
            st = BanditState(
                organization_id=experiment.organization_id,
                experiment_id=experiment.id,
                route_id=route.id,
                algorithm=experiment.algorithm,
                state_json=policy.initial_state(),
                model_version=experiment.policy_version,
                observations=0,
                cumulative_reward=Decimal("0.000000"),
            )
            db.add(st)
            existing[route.id] = st
            created = True
    if created:
        db.commit()
        for s in existing.values():
            db.refresh(s)
    return existing


def record_feedback_and_update_policy(
    db: Session,
    experiment: Experiment,
    inf_request: InferenceRequest,
    reward_value: float,
    event_type: str,
    source: str,
    idempotency_key: str,
    quality_score: float | None = None,
    metadata: dict[str, Any] | None = None,
) -> tuple[FeedbackEvent, bool, dict[str, Any]]:
    """Persist idempotent feedback event and update isolated experiment bandit_state.

    Returns (feedback_event, was_deduplicated, optimization_info).
    """
    existing = (
        db.query(FeedbackEvent)
        .filter(
            FeedbackEvent.experiment_id == experiment.id,
            FeedbackEvent.idempotency_key == idempotency_key,
        )
        .first()
    )
    if existing:
        return existing, True, {"deduplicated": True, "policy_version": experiment.policy_version}

    fb = FeedbackEvent(
        organization_id=experiment.organization_id,
        experiment_id=experiment.id,
        request_id=inf_request.id,
        event_type=event_type,
        reward=Decimal(str(round(reward_value, 6))),
        quality_score=(
            Decimal(str(round(quality_score, 6))) if quality_score is not None else None
        ),
        source=source,
        event_metadata=metadata or {},
        idempotency_key=idempotency_key,
    )
    db.add(fb)

    # Update InferenceResult if user feedback overrides quality/reward
    if event_type in ("user_rating", "ad_click", "ad_conversion", "manual_override"):
        res = db.query(InferenceResult).filter(InferenceResult.request_id == inf_request.id).first()
        if res:
            if quality_score is not None:
                res.quality_score = Decimal(str(round(quality_score, 6)))
                res.quality_source = source
            res.reward = Decimal(str(round(reward_value, 6)))

    # Load and update ONLY this experiment + route's bandit state
    route = db.query(InferenceRoute).filter(InferenceRoute.id == inf_request.selected_route_id).first()
    if route:
        states = ensure_bandit_states(db, experiment, [route])
        state_row = states[route.id]
        policy = OnlinePolicyRegistry(
            experiment.algorithm, (experiment.configuration or {}).get("policy_params")
        )
        updated_json = policy.update_route(
            state_row.state_json, inf_request.query_context, reward_value
        )
        state_row.state_json = updated_json
        state_row.observations = int(updated_json.get("observations", state_row.observations + 1))
        state_row.cumulative_reward = Decimal(
            str(round(float(updated_json.get("cumulative_reward", float(state_row.cumulative_reward) + reward_value)), 6))
        )
        state_row.model_version = experiment.policy_version + 1
        state_row.updated_at = datetime.now(timezone.utc)

    experiment.policy_version += 1
    experiment.observations_count += 1
    experiment.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(fb)

    opt_run = maybe_trigger_checkpoint(db, experiment.id)
    return (
        fb,
        False,
        {
            "deduplicated": False,
            "policy_version": experiment.policy_version,
            "allocation_version": experiment.allocation_version,
            "checkpoint_triggered": opt_run is not None,
            "optimization_run_id": opt_run.id if opt_run else None,
        },
    )
