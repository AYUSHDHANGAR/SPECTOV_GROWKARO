from __future__ import annotations

import hashlib
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.ml.graph_planner import (
    ComplexityAssessment,
    ComplexityEstimator,
    ComputationalGraphPlanner,
    ExecutionPlan,
    estimate_execution_confidence,
)
from app.ml.tools import run_deterministic_external_tool
from app.models.orm import Experiment, InferenceRoute
from app.services.budget_service import reserve_budget, to_money
from app.services.inference_service import execute_route, retrieve_rag_context


@dataclass
class GraphExecutionOutcome:
    assessment: ComplexityAssessment
    plan: ExecutionPlan
    final_route: InferenceRoute
    execution_mode: str
    response_text: str
    quality_score: float
    quality_source: str
    total_latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    total_actual_cost: Decimal
    total_reserved_cost: Decimal
    success: bool
    confidence_score: float
    confidence_reasons: list[str]
    escalations_count: int
    termination_reason: str
    execution_trace: list[dict[str, Any]]
    budget_fallback: bool
    budget_reason: str


def _pick_route_for_tier(routes_by_key: dict[str, InferenceRoute], available: list[InferenceRoute], tier: str) -> InferenceRoute:
    mapping = {
        "small": "route-a-small",
        "medium": "route-b-rag",
        "reasoning": "route-c-reasoning",
        "verifier": "route-d-verified",
    }
    key = mapping.get(tier)
    if key and key in routes_by_key and routes_by_key[key] in available:
        return routes_by_key[key]
    return available[0]


async def execute_dynamic_computational_graph(
    db: Session,
    experiment: Experiment,
    request_id: str,
    prompt: str,
    context: dict[str, Any],
    available_routes: list[InferenceRoute],
    bandit_preferred_route: InferenceRoute,
    reference_answer: str | None = None,
    modalities: list[str] | None = None,
    risk_level: str | None = None,
    confidence_threshold: float = 0.72,
    max_escalations: int = 2,
    remaining_budget: float = 100.0,
) -> GraphExecutionOutcome:
    """Execute Input -> Complexity Estimator -> Graph Plan -> Execution -> Confidence -> Escalation/Termination."""
    estimator = ComplexityEstimator()
    planner = ComputationalGraphPlanner()
    routes_by_key = {r.route_key: r for r in available_routes}

    assessment = estimator.assess(
        prompt=prompt,
        context=context,
        modalities=modalities,
        risk_level=risk_level,
        remaining_budget=remaining_budget,
    )
    latency_sla = float(context.get("latency_constraint_ms", 5000.0))
    plan = planner.build_plan(
        assessment=assessment,
        bandit_preferred_route_key=bandit_preferred_route.route_key,
        confidence_threshold=confidence_threshold,
        latency_constraint_ms=latency_sla,
    )

    trace: list[dict[str, Any]] = [
        {
            "node_id": "complexity",
            "component": "ComplexityEstimator",
            "hop": 0,
            "latency_ms": 2.0,
            "cost_usd": 0.0,
            "status": "completed",
            "output": f"tier={assessment.tier}, score={assessment.complexity_score:.2f}, risk={assessment.risk_level}",
        }
    ]

    initial_route = _pick_route_for_tier(routes_by_key, available_routes, plan.primary_model_tier)
    if any(n.node_id == "verifier" for n in plan.nodes) and "route-d-verified" in routes_by_key:
        reserve_route = routes_by_key["route-d-verified"]
    else:
        reserve_route = initial_route

    init_est_cost = to_money(max(plan.estimated_cost, float((reserve_route.cost_parameters or {}).get("estimated_cost", 0.0012))))
    reserved_ok, budget_reason, _rem = reserve_budget(
        db=db,
        experiment_id=experiment.id,
        route_id=reserve_route.id,
        request_id=request_id,
        estimated_cost=init_est_cost,
        route_key=reserve_route.route_key,
        step_tag="init",
    )

    total_reserved = Decimal("0.000000")
    total_actual = Decimal("0.000000")
    total_latency = 2.0
    total_p_tok = 0
    total_c_tok = 0

    if not reserved_ok:
        # Try cheapest available fallback
        fallback_route = sorted(
            available_routes,
            key=lambda r: (0 if r.is_fallback else 1, float((r.cost_parameters or {}).get("estimated_cost", 1.0))),
        )[0]
        fb_cost = to_money((fallback_route.cost_parameters or {}).get("estimated_cost", 0.0012))
        fb_ok, fb_reason, _ = reserve_budget(
            db=db,
            experiment_id=experiment.id,
            route_id=fallback_route.id,
            request_id=request_id,
            estimated_cost=fb_cost,
            route_key=fallback_route.route_key,
            step_tag="fb",
        )
        if not fb_ok:
            trace.append(
                {
                    "node_id": "budget_fallback",
                    "component": "SafetyFallback",
                    "hop": 0,
                    "latency_ms": 12.0,
                    "cost_usd": 0.0,
                    "status": "budget_fallback",
                    "output": f"Budget depleted ({budget_reason}); zero-cost safe termination.",
                }
            )
            return GraphExecutionOutcome(
                assessment=assessment,
                plan=plan,
                final_route=fallback_route,
                execution_mode="deterministic_mock",
                response_text=f"[Budget Exhausted Safe Fallback — {fallback_route.name}] Terminated safely without overspending ({budget_reason}).",
                quality_score=0.40,
                quality_source="deterministic_validator",
                total_latency_ms=14.0,
                prompt_tokens=0,
                completion_tokens=0,
                total_actual_cost=Decimal("0.000000"),
                total_reserved_cost=Decimal("0.000000"),
                success=True,
                confidence_score=0.40,
                confidence_reasons=[f"Budget depleted: {budget_reason}"],
                escalations_count=0,
                termination_reason="budget_exhausted_fallback",
                execution_trace=trace,
                budget_fallback=True,
                budget_reason=budget_reason,
            )
        total_reserved += fb_cost
        reserve_route = fallback_route
        plan.primary_model_tier = "small"
        budget_reason = f"downgraded_to_fallback:{fb_reason}"
    else:
        total_reserved += init_est_cost

    # Execute pre-model nodes in the generated DAG
    rag_docs: list[dict[str, Any]] = []
    tool_output: dict[str, Any] | None = None
    multimodal_summary = ""

    if any(n.node_id == "multimodal" for n in plan.nodes):
        mod_cost = 0.0008
        mod_lat = 135.0
        total_actual += to_money(mod_cost)
        total_latency += mod_lat
        multimodal_summary = f"vision={assessment.needs_vision}, audio={assessment.needs_audio}"
        trace.append(
            {
                "node_id": "multimodal",
                "component": "VisionAudioProcessor",
                "hop": 0,
                "latency_ms": mod_lat,
                "cost_usd": mod_cost,
                "status": "completed",
                "output": f"Extracted multimodal features ({multimodal_summary})",
            }
        )

    if any(n.node_id == "rag" for n in plan.nodes):
        rag_docs = retrieve_rag_context(prompt, top_k=2)
        rag_cost = 0.0005
        rag_lat = 68.0
        total_actual += to_money(rag_cost)
        total_latency += rag_lat
        trace.append(
            {
                "node_id": "rag",
                "component": "RAGRetriever",
                "hop": 0,
                "latency_ms": rag_lat,
                "cost_usd": rag_cost,
                "status": "completed",
                "output": f"Retrieved {len(rag_docs)} docs (top='{rag_docs[0]['title'] if rag_docs else 'none'}')",
            }
        )

    if any(n.node_id == "tool" for n in plan.nodes):
        tool_output = run_deterministic_external_tool(prompt, context)
        tool_cost = 0.0002
        tool_lat = 26.0
        total_actual += to_money(tool_cost)
        total_latency += tool_lat
        trace.append(
            {
                "node_id": "tool",
                "component": "ExternalToolExecutor",
                "hop": 0,
                "latency_ms": tool_lat,
                "cost_usd": tool_cost,
                "status": "completed" if tool_output.get("success") else "failed",
                "output": tool_output.get("summary", "Executed tool"),
            }
        )

    # Execute primary model node
    model_route = _pick_route_for_tier(routes_by_key, available_routes, plan.primary_model_tier)
    aug_prompt = prompt
    if tool_output and tool_output.get("summary"):
        aug_prompt = f"{aug_prompt}\n\n[Tool Output]: {tool_output['summary']}"
    if multimodal_summary:
        aug_prompt = f"{aug_prompt}\n\n[Multimodal Context]: {multimodal_summary}"

    exec_out = await execute_route(model_route, aug_prompt, context, reference_answer)
    total_actual += to_money(exec_out.actual_cost)
    total_latency += exec_out.latency_ms
    total_p_tok += exec_out.prompt_tokens
    total_c_tok += exec_out.completion_tokens
    current_response = exec_out.response_text
    current_quality = exec_out.quality_score
    current_q_src = exec_out.quality_source
    current_mode = exec_out.execution_mode
    current_success = exec_out.success
    final_route = model_route

    trace.append(
        {
            "node_id": "primary_model",
            "component": f"Model({plan.primary_model_tier})",
            "hop": 0,
            "latency_ms": round(exec_out.latency_ms, 2),
            "cost_usd": exec_out.actual_cost,
            "status": "completed" if exec_out.success else "failed",
            "output": f"{model_route.route_key}: quality={current_quality:.3f}",
        }
    )

    # Execute Verifier if planned initially
    verifier_passed: bool | None = None
    if any(n.node_id == "verifier" for n in plan.nodes):
        ver_route = _pick_route_for_tier(routes_by_key, available_routes, "verifier")
        ver_out = await execute_route(ver_route, f"Verify: {aug_prompt}", context, reference_answer)
        verifier_passed = ver_out.success and ver_out.quality_score >= 0.65
        total_actual += to_money(ver_out.actual_cost)
        total_latency += ver_out.latency_ms
        total_p_tok += ver_out.prompt_tokens
        total_c_tok += ver_out.completion_tokens
        current_quality = max(current_quality, ver_out.quality_score)
        final_route = ver_route
        current_response = f"{current_response}\n\n[Verifier Check]: {'PASSED' if verifier_passed else 'FLAGGED'} (quality={ver_out.quality_score:.3f})"
        trace.append(
            {
                "node_id": "verifier",
                "component": "VerifierModel",
                "hop": 0,
                "latency_ms": round(ver_out.latency_ms, 2),
                "cost_usd": ver_out.actual_cost,
                "status": "completed" if verifier_passed else "flagged",
                "output": f"verifier_passed={verifier_passed}, quality={ver_out.quality_score:.3f}",
            }
        )

    # Confidence Check + Automatic Escalation Loop
    current_tier = plan.primary_model_tier
    confidence, conf_reasons = estimate_execution_confidence(
        assessment=assessment,
        model_tier=current_tier,
        quality_score=current_quality,
        rag_docs_count=len(rag_docs),
        tool_result=tool_output,
        verifier_passed=verifier_passed,
    )
    trace.append(
        {
            "node_id": "confidence_gate_0",
            "component": "ConfidenceCheck",
            "hop": 0,
            "latency_ms": 2.0,
            "cost_usd": 0.0,
            "status": "passed" if confidence >= confidence_threshold else "escalate",
            "output": f"confidence={confidence:.3f} (threshold={confidence_threshold:.2f})",
        }
    )

    escalations = 0
    termination_reason = "confidence_satisfied"

    while confidence < confidence_threshold and escalations < max_escalations:
        next_hop = escalations + 1
        # Choose escalation target
        if current_tier == "small":
            next_tier = "medium"
        elif current_tier == "medium":
            next_tier = "reasoning"
        else:
            next_tier = "verifier"

        esc_route = _pick_route_for_tier(routes_by_key, available_routes, next_tier)
        esc_est_cost = to_money((esc_route.cost_parameters or {}).get("estimated_cost", 0.008))
        esc_ok, esc_reason, _ = reserve_budget(
            db=db,
            experiment_id=experiment.id,
            route_id=esc_route.id,
            request_id=request_id,
            estimated_cost=esc_est_cost,
            route_key=esc_route.route_key,
            step_tag=f"esc{next_hop}",
        )
        if not esc_ok:
            termination_reason = f"escalation_blocked_by_budget:{esc_reason}"
            trace.append(
                {
                    "node_id": f"escalation_{next_hop}",
                    "component": "EscalationGuard",
                    "hop": next_hop,
                    "latency_ms": 1.0,
                    "cost_usd": 0.0,
                    "status": "stopped",
                    "output": f"Stopped escalation: {esc_reason}",
                }
            )
            break

        total_reserved += esc_est_cost
        escalations = next_hop
        current_tier = "reasoning" if next_tier == "verifier" else next_tier

        # If RAG wasn't executed yet, retrieve now during escalation
        if not rag_docs:
            rag_docs = retrieve_rag_context(prompt, top_k=2)
            total_actual += to_money(0.0005)
            total_latency += 55.0

        esc_out = await execute_route(esc_route, aug_prompt, context, reference_answer)
        total_actual += to_money(esc_out.actual_cost)
        total_latency += esc_out.latency_ms
        total_p_tok += esc_out.prompt_tokens
        total_c_tok += esc_out.completion_tokens
        current_quality = max(current_quality, esc_out.quality_score)
        current_response = esc_out.response_text
        current_success = current_success and esc_out.success
        final_route = esc_route
        if next_tier == "verifier":
            verifier_passed = esc_out.success and esc_out.quality_score >= 0.65

        confidence, conf_reasons = estimate_execution_confidence(
            assessment=assessment,
            model_tier=current_tier,
            quality_score=current_quality,
            rag_docs_count=len(rag_docs),
            tool_result=tool_output,
            verifier_passed=verifier_passed,
        )
        trace.append(
            {
                "node_id": f"escalation_{next_hop}",
                "component": f"Escalated({esc_route.route_key})",
                "hop": next_hop,
                "latency_ms": round(esc_out.latency_ms, 2),
                "cost_usd": esc_out.actual_cost,
                "status": "passed" if confidence >= confidence_threshold else "completed",
                "output": f"confidence={confidence:.3f}, quality={current_quality:.3f}",
            }
        )

    if confidence >= confidence_threshold:
        termination_reason = "early_termination_confident" if escalations == 0 else "escalated_confidence_satisfied"
    elif termination_reason == "confidence_satisfied":
        termination_reason = "max_escalations_reached"

    return GraphExecutionOutcome(
        assessment=assessment,
        plan=plan,
        final_route=final_route,
        execution_mode=current_mode,
        response_text=current_response,
        quality_score=round(current_quality, 4),
        quality_source=current_q_src,
        total_latency_ms=round(total_latency, 3),
        prompt_tokens=total_p_tok,
        completion_tokens=total_c_tok,
        total_actual_cost=total_actual,
        total_reserved_cost=total_reserved,
        success=current_success,
        confidence_score=confidence,
        confidence_reasons=conf_reasons,
        escalations_count=escalations,
        termination_reason=termination_reason,
        execution_trace=trace,
        budget_fallback=not reserved_ok,
        budget_reason=budget_reason,
    )
