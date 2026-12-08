from __future__ import annotations

import hashlib
from decimal import Decimal
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.ml.policy_registry import OnlinePolicyRegistry
from app.models.orm import (
    Budget,
    Experiment,
    GraphExecutionTrace,
    InferenceRequest,
    InferenceResult,
    InferenceRoute,
)
from app.services.allocation_service import get_active_allocations, initialize_uniform_allocations
from app.services.budget_service import reserve_budget, settle_budget, to_money
from app.services.graph_executor_service import execute_dynamic_computational_graph
from app.services.inference_service import execute_route, is_circuit_open, seed_default_routes_for_experiment
from app.services.online_learning_service import ensure_bandit_states, record_feedback_and_update_policy
from app.services.reward_service import evaluate_and_compute_reward


def _extract_prompt_context(prompt: str, context: dict[str, Any] | None, budget: Budget | None) -> dict[str, Any]:
    ctx = dict(context or {})
    lower = prompt.lower()
    ctx.setdefault("query_length", len(prompt))
    if "complexity_estimate" not in ctx:
        heuristic = min(1.0, 0.20 + len(prompt) / 900.0 + (0.25 if any(k in lower for k in ("prove", "derive", "compare", "analyze", "architecture", "algorithm", "optimize")) else 0.0))
        ctx["complexity_estimate"] = round(heuristic, 4)
    ctx.setdefault(
        "requires_retrieval",
        any(k in lower for k in ("rag", "document", "policy", "how does", "cite", "knowledge", "according to", "guideline")),
    )
    ctx.setdefault("requires_tool", False)
    ctx.setdefault("reasoning_difficulty", ctx["complexity_estimate"])
    ctx.setdefault("latency_constraint_ms", 2500.0)
    ctx.setdefault("domain", "general")
    if budget and budget.total_budget > 0:
        ctx["available_budget_ratio"] = round(float(budget.remaining_amount / budget.total_budget), 4)
    else:
        ctx["available_budget_ratio"] = 0.0
    if settings.prompt_retention_mode == "redacted":
        ctx["prompt_preview"] = prompt[:160]
    return ctx


async def handle_live_inference_request(
    db: Session,
    experiment: Experiment,
    prompt: str,
    context: dict[str, Any] | None = None,
    reference_answer: str | None = None,
    preferred_route_key: str | None = None,
    auto_feedback: bool = True,
    modalities: list[str] | None = None,
    risk_level: str | None = None,
    confidence_threshold: float = 0.72,
    max_escalations: int = 2,
    enable_dynamic_graph: bool = True,
) -> dict[str, Any]:
    if experiment.status not in ("running", "draft"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Experiment is '{experiment.status}' and cannot serve live traffic",
        )
    if experiment.status == "draft":
        experiment.status = "running"
        db.commit()

    routes = (
        db.query(InferenceRoute)
        .filter(InferenceRoute.experiment_id == experiment.id)
        .order_by(InferenceRoute.created_at.asc())
        .all()
    )
    if not routes:
        routes = seed_default_routes_for_experiment(db, experiment)

    initialize_uniform_allocations(db, experiment, routes)
    allocs = get_active_allocations(db, experiment.id)
    budget = db.query(Budget).filter(Budget.experiment_id == experiment.id).first()
    enriched_ctx = _extract_prompt_context(prompt, context, budget)

    available_routes = [
        r for r in routes if r.availability in ("available", "degraded") and not is_circuit_open(r.id)
    ]
    if not available_routes:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No available routes for this experiment",
        )

    states = ensure_bandit_states(db, experiment, available_routes)
    states_json_map = {r.id: states[r.id].state_json for r in available_routes}

    policy = OnlinePolicyRegistry(
        experiment.algorithm, (experiment.configuration or {}).get("policy_params")
    )
    arm_scores = policy.score_routes(states_json_map, enriched_ctx, experiment.observations_count)

    warmup_ab = int((experiment.configuration or {}).get("warmup_ab_rounds", 0)) if experiment.domain == "live_ads" else 0
    in_ab_warmup = bool(
        experiment.domain == "live_ads"
        and warmup_ab > 0
        and int(experiment.observations_count or 0) < warmup_ab
        and not preferred_route_key
    )

    if in_ab_warmup:
        ab_idx = int(experiment.observations_count or 0) % len(available_routes)
        chosen_route = available_routes[ab_idx]
        chosen_score = arm_scores[chosen_route.id]
        chosen_alloc = allocs.get(chosen_route.id, 100.0 / len(available_routes))
        selection_reason = {
            "algorithm": f"initial_ab_testing ({int(experiment.observations_count or 0) + 1}/{warmup_ab} -> {experiment.algorithm})",
            "phase": "initial_ab_testing",
            "policy_score": round(chosen_score["score"], 6),
            "mean_estimate": round(chosen_score["mean_estimate"], 6),
            "allocation_pct": chosen_alloc,
            "fallback_used": False,
            "budget_reason": "reserved",
        }
    else:
        # Combine online bandit score with budget allocation share (constrained routing)
        ranked_routes = []
        for r in available_routes:
            raw_score = arm_scores[r.id]["score"]
            alloc_pct = allocs.get(r.id, 100.0 / len(available_routes))
            alloc_boost = 0.05 * (alloc_pct / 100.0)
            combined = raw_score + alloc_boost
            ranked_routes.append((combined, r, arm_scores[r.id], alloc_pct))
        ranked_routes.sort(key=lambda item: item[0], reverse=True)

        chosen_route = ranked_routes[0][1]
        selection_reason: dict[str, Any] = {
            "algorithm": experiment.algorithm,
            "phase": "rl_live_optimization" if experiment.domain == "live_ads" else "adaptive_routing",
            "policy_score": round(ranked_routes[0][2]["score"], 6),
            "mean_estimate": round(ranked_routes[0][2]["mean_estimate"], 6),
            "allocation_pct": ranked_routes[0][3],
            "fallback_used": False,
            "budget_reason": "reserved",
        }

    if preferred_route_key:
        override = next((r for r in available_routes if r.route_key == preferred_route_key), None)
        if override:
            chosen_route = override
            selection_reason["operator_route_override"] = preferred_route_key

    request_id = str(uuid4())
    prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()

    # Self-Optimizing Computational Graph Pathway for ai_inference when enabled (and not operator-overridden)
    if experiment.domain == "ai_inference" and enable_dynamic_graph and not preferred_route_key:
        inf_req = InferenceRequest(
            id=request_id,
            organization_id=experiment.organization_id,
            experiment_id=experiment.id,
            execution_mode="deterministic_mock",
            query_context=enriched_ctx,
            prompt_hash=prompt_hash,
            selected_route_id=chosen_route.id,
            policy_version=experiment.policy_version,
            allocation_version=experiment.allocation_version,
            selection_reason=selection_reason,
            reserved_cost=Decimal("0.000000"),
            request_status="pending",
        )
        db.add(inf_req)
        db.commit()
        db.refresh(inf_req)

        graph_out = await execute_dynamic_computational_graph(
            db=db,
            experiment=experiment,
            request_id=request_id,
            prompt=prompt,
            context=enriched_ctx,
            available_routes=available_routes,
            bandit_preferred_route=chosen_route,
            reference_answer=reference_answer,
            modalities=modalities,
            risk_level=risk_level,
            confidence_threshold=confidence_threshold,
            max_escalations=max_escalations,
            remaining_budget=float(budget.remaining_amount) if budget else 100.0,
        )

        chosen_route = graph_out.final_route
        selection_reason.update(
            {
                "dynamic_graph": True,
                "tier": graph_out.assessment.tier,
                "complexity_score": graph_out.assessment.complexity_score,
                "confidence_score": graph_out.confidence_score,
                "escalations_count": graph_out.escalations_count,
                "termination_reason": graph_out.termination_reason,
                "fallback_used": graph_out.budget_fallback,
                "budget_reason": graph_out.budget_reason,
            }
        )
        inf_req.selected_route_id = chosen_route.id
        inf_req.execution_mode = graph_out.execution_mode
        inf_req.selection_reason = selection_reason
        inf_req.reserved_cost = graph_out.total_reserved_cost
        inf_req.request_status = (
            "budget_fallback"
            if graph_out.budget_fallback
            else ("completed" if graph_out.success else "failed")
        )

        if graph_out.total_reserved_cost > Decimal("0"):
            settle_budget(
                db=db,
                experiment_id=experiment.id,
                route_id=chosen_route.id,
                request_id=request_id,
                reserved_amount=graph_out.total_reserved_cost,
                actual_cost=graph_out.total_actual_cost,
            )

        reward_breakdown = evaluate_and_compute_reward(
            experiment_config=experiment.configuration,
            quality_score=graph_out.quality_score,
            latency_ms=graph_out.total_latency_ms,
            actual_cost=float(graph_out.total_actual_cost),
            success=graph_out.success,
        )
        graph_payload = {
            "assessment": graph_out.assessment.to_dict(),
            "plan": graph_out.plan.to_dict(),
            "execution_trace": graph_out.execution_trace,
            "confidence_score": graph_out.confidence_score,
            "confidence_threshold": confidence_threshold,
            "confidence_reasons": graph_out.confidence_reasons,
            "escalations_count": graph_out.escalations_count,
            "termination_reason": graph_out.termination_reason,
        }
        inf_res = InferenceResult(
            request_id=inf_req.id,
            organization_id=experiment.organization_id,
            response_metadata={
                "response_preview": graph_out.response_text[:400],
                "graph_execution": graph_payload,
            },
            quality_score=Decimal(str(round(graph_out.quality_score, 6))),
            quality_source=graph_out.quality_source,
            latency_ms=Decimal(str(round(graph_out.total_latency_ms, 3))),
            token_usage={
                "prompt_tokens": graph_out.prompt_tokens,
                "completion_tokens": graph_out.completion_tokens,
                "total_tokens": graph_out.prompt_tokens + graph_out.completion_tokens,
            },
            actual_cost=graph_out.total_actual_cost,
            success=graph_out.success,
            reward=Decimal(str(round(reward_breakdown.total_reward, 6))),
            reward_components=reward_breakdown.to_dict(),
        )
        db.add(inf_res)
        db.add(
            GraphExecutionTrace(
                organization_id=experiment.organization_id,
                experiment_id=experiment.id,
                request_id=inf_req.id,
                tier=graph_out.assessment.tier,
                complexity_score=Decimal(str(round(graph_out.assessment.complexity_score, 4))),
                primary_model_tier=graph_out.plan.primary_model_tier,
                confidence_score=Decimal(str(round(graph_out.confidence_score, 4))),
                confidence_threshold=Decimal(str(round(confidence_threshold, 4))),
                escalations_count=graph_out.escalations_count,
                termination_reason=graph_out.termination_reason,
                planned_nodes=graph_out.plan.to_dict().get("nodes", []),
                execution_trace=graph_out.execution_trace,
                total_latency_ms=Decimal(str(round(graph_out.total_latency_ms, 3))),
                total_cost=graph_out.total_actual_cost,
            )
        )
        db.commit()

        learning_info: dict[str, Any] = {"policy_version": experiment.policy_version, "checkpoint_triggered": False}
        if auto_feedback:
            _fb, _dedup, learning_info = record_feedback_and_update_policy(
                db=db,
                experiment=experiment,
                inf_request=inf_req,
                reward_value=reward_breakdown.total_reward,
                event_type="auto_evaluation",
                source=graph_out.quality_source,
                idempotency_key=f"auto:{inf_req.id}",
                quality_score=graph_out.quality_score,
                metadata={"reward_components": reward_breakdown.to_dict()},
            )

        if budget:
            db.refresh(budget)
        return {
            "request_id": inf_req.id,
            "experiment_id": experiment.id,
            "execution_mode": graph_out.execution_mode,
            "selected_route": {
                "id": chosen_route.id,
                "route_key": chosen_route.route_key,
                "name": chosen_route.name,
                "route_type": chosen_route.route_type,
                "provider": chosen_route.provider,
                "model": chosen_route.model,
                "configuration": chosen_route.configuration or {},
                "cost_parameters": chosen_route.cost_parameters or {},
            },
            "request_status": inf_req.request_status,
            "policy_version": inf_req.policy_version,
            "allocation_version": inf_req.allocation_version,
            "selection_reason": selection_reason,
            "response_text": graph_out.response_text,
            "telemetry": {
                "quality_score": graph_out.quality_score,
                "quality_source": graph_out.quality_source,
                "latency_ms": graph_out.total_latency_ms,
                "token_usage": inf_res.token_usage,
                "actual_cost": float(graph_out.total_actual_cost),
                "success": graph_out.success,
            },
            "reward": reward_breakdown.to_dict(),
            "online_learning": learning_info,
            "remaining_budget": float(budget.remaining_amount) if budget else None,
            "graph_execution": graph_payload,
        }

    est_cost = to_money((chosen_route.cost_parameters or {}).get("estimated_cost", 0.002))

    # Persist pending request first so foreign keys on budget_ledger(request_id) always hold
    inf_req = InferenceRequest(
        id=request_id,
        organization_id=experiment.organization_id,
        experiment_id=experiment.id,
        execution_mode="deterministic_mock",
        query_context=enriched_ctx,
        prompt_hash=prompt_hash,
        selected_route_id=chosen_route.id,
        policy_version=experiment.policy_version,
        allocation_version=experiment.allocation_version,
        selection_reason=selection_reason,
        reserved_cost=Decimal("0.000000"),
        request_status="pending",
    )
    db.add(inf_req)
    db.commit()
    db.refresh(inf_req)

    reserved_ok, budget_reason, _rem = reserve_budget(
        db=db,
        experiment_id=experiment.id,
        route_id=chosen_route.id,
        request_id=request_id,
        estimated_cost=est_cost,
        route_key=chosen_route.route_key,
    )

    request_status = "reserved"
    if not reserved_ok:
        # Try fallback or cheapest route if budget was tight
        fallback_candidates = sorted(
            available_routes,
            key=lambda r: (0 if r.is_fallback else 1, float((r.cost_parameters or {}).get("estimated_cost", 1.0))),
        )
        fallback_reserved = False
        for fb_route in fallback_candidates:
            fb_cost = to_money((fb_route.cost_parameters or {}).get("estimated_cost", 0.001))
            ok_fb, fb_reason, _ = reserve_budget(
                db=db,
                experiment_id=experiment.id,
                route_id=fb_route.id,
                request_id=request_id,
                estimated_cost=fb_cost,
                route_key=fb_route.route_key,
            )
            if ok_fb:
                chosen_route = fb_route
                est_cost = fb_cost
                fallback_reserved = True
                selection_reason["fallback_used"] = True
                selection_reason["budget_reason"] = f"primary_blocked:{budget_reason};fallback:{fb_route.route_key}"
                break

        if not fallback_reserved:
            # Hard budget exhaustion: execute zero-cost deterministic safety fallback without overspending
            fallback_route = fallback_candidates[0]
            chosen_route = fallback_route
            est_cost = Decimal("0.000000")
            request_status = "budget_fallback"
            selection_reason["fallback_used"] = True
            selection_reason["budget_reason"] = budget_reason

    inf_req.selected_route_id = chosen_route.id
    inf_req.selection_reason = selection_reason
    inf_req.reserved_cost = est_cost
    inf_req.request_status = request_status
    db.commit()
    db.refresh(inf_req)

    # Execute route (or zero-cost budget safety fallback notice if depleted)
    if request_status == "budget_fallback":
        from app.services.inference_service import RouteExecutionOutput

        exec_out = RouteExecutionOutput(
            execution_mode="deterministic_mock",
            response_text=f"[Budget Exhausted Safe Fallback — {chosen_route.name}] Remaining budget reached zero ({budget_reason}). Request safely handled without overspending.",
            response_metadata={"budget_fallback": True, "budget_reason": budget_reason},
            quality_score=0.40,
            quality_source="deterministic_validator",
            latency_ms=15.0,
            prompt_tokens=0,
            completion_tokens=0,
            actual_cost=0.0,
            success=True,
        )
    else:
        exec_out = await execute_route(chosen_route, prompt, enriched_ctx, reference_answer)

    inf_req.execution_mode = exec_out.execution_mode
    inf_req.request_status = (
        "budget_fallback"
        if request_status == "budget_fallback"
        else ("completed" if exec_out.success else "failed")
    )

    actual_cost_dec = Decimal("0.000000") if request_status == "budget_fallback" else to_money(exec_out.actual_cost)
    if est_cost > Decimal("0"):
        settle_budget(
            db=db,
            experiment_id=experiment.id,
            route_id=chosen_route.id,
            request_id=request_id,
            reserved_amount=est_cost,
            actual_cost=actual_cost_dec,
        )

    reward_breakdown = evaluate_and_compute_reward(
        experiment_config=experiment.configuration,
        quality_score=exec_out.quality_score,
        latency_ms=exec_out.latency_ms,
        actual_cost=float(actual_cost_dec),
        success=exec_out.success,
    )

    inf_res = InferenceResult(
        request_id=inf_req.id,
        organization_id=experiment.organization_id,
        response_metadata={**exec_out.response_metadata, "response_preview": exec_out.response_text[:400]},
        quality_score=Decimal(str(round(exec_out.quality_score, 6))),
        quality_source=exec_out.quality_source,
        latency_ms=Decimal(str(round(exec_out.latency_ms, 3))),
        token_usage={
            "prompt_tokens": exec_out.prompt_tokens,
            "completion_tokens": exec_out.completion_tokens,
            "total_tokens": exec_out.prompt_tokens + exec_out.completion_tokens,
        },
        actual_cost=actual_cost_dec,
        success=exec_out.success,
        reward=Decimal(str(round(reward_breakdown.total_reward, 6))),
        reward_components=reward_breakdown.to_dict(),
    )
    db.add(inf_res)
    db.commit()

    learning_info: dict[str, Any] = {"policy_version": experiment.policy_version, "checkpoint_triggered": False}
    if auto_feedback:
        event_type = "ad_click" if experiment.domain == "live_ads" else "auto_evaluation"
        _fb, _dedup, learning_info = record_feedback_and_update_policy(
            db=db,
            experiment=experiment,
            inf_request=inf_req,
            reward_value=reward_breakdown.total_reward,
            event_type=event_type,
            source=exec_out.quality_source,
            idempotency_key=f"auto:{inf_req.id}",
            quality_score=exec_out.quality_score,
            metadata={"reward_components": reward_breakdown.to_dict()},
        )

    db.refresh(budget) if budget else None
    return {
        "request_id": inf_req.id,
        "experiment_id": experiment.id,
        "execution_mode": exec_out.execution_mode,
        "selected_route": {
            "id": chosen_route.id,
            "route_key": chosen_route.route_key,
            "name": chosen_route.name,
            "route_type": chosen_route.route_type,
            "provider": chosen_route.provider,
            "model": chosen_route.model,
            "configuration": chosen_route.configuration or {},
            "cost_parameters": chosen_route.cost_parameters or {},
        },
        "request_status": inf_req.request_status,
        "policy_version": inf_req.policy_version,
        "allocation_version": inf_req.allocation_version,
        "selection_reason": selection_reason,
        "response_text": exec_out.response_text,
        "telemetry": {
            "quality_score": exec_out.quality_score,
            "quality_source": exec_out.quality_source,
            "latency_ms": exec_out.latency_ms,
            "token_usage": inf_res.token_usage,
            "actual_cost": float(actual_cost_dec),
            "success": exec_out.success,
        },
        "reward": reward_breakdown.to_dict(),
        "online_learning": learning_info,
        "remaining_budget": float(budget.remaining_amount) if budget else None,
    }
