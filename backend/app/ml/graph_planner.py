from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ComplexityAssessment:
    complexity_score: float
    tier: str  # "easy" | "moderate" | "high_risk"
    needs_retrieval: bool
    needs_vision: bool
    needs_audio: bool
    needs_tool: bool
    needs_verification: bool
    risk_level: str
    allocated_budget_usd: float
    reasons: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "complexity_score": round(self.complexity_score, 4),
            "tier": self.tier,
            "needs_retrieval": self.needs_retrieval,
            "needs_vision": self.needs_vision,
            "needs_audio": self.needs_audio,
            "needs_tool": self.needs_tool,
            "needs_verification": self.needs_verification,
            "risk_level": self.risk_level,
            "allocated_budget_usd": round(self.allocated_budget_usd, 6),
            "reasons": self.reasons,
        }


@dataclass(frozen=True)
class GraphNode:
    node_id: str
    component_type: str  # "complexity_estimator" | "vision_audio" | "rag_retriever" | "external_tool" | "model" | "verifier"
    label: str
    model_tier: str | None = None
    estimated_cost: float = 0.0
    estimated_latency_ms: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "component_type": self.component_type,
            "label": self.label,
            "model_tier": self.model_tier,
            "estimated_cost": round(self.estimated_cost, 6),
            "estimated_latency_ms": round(self.estimated_latency_ms, 2),
        }


@dataclass
class ExecutionPlan:
    tier: str
    primary_model_tier: str  # "small" | "medium" | "reasoning"
    nodes: list[GraphNode] = field(default_factory=list)
    edges: list[tuple[str, str]] = field(default_factory=list)
    estimated_cost: float = 0.0
    estimated_latency_ms: float = 0.0
    confidence_threshold: float = 0.72

    def to_dict(self) -> dict[str, Any]:
        return {
            "tier": self.tier,
            "primary_model_tier": self.primary_model_tier,
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": [{"from": s, "to": t} for s, t in self.edges],
            "estimated_cost": round(self.estimated_cost, 6),
            "estimated_latency_ms": round(self.estimated_latency_ms, 2),
            "confidence_threshold": round(self.confidence_threshold, 4),
        }


class ComplexityEstimator:
    """Estimates query complexity, risk, required modalities, tools, and budget slice."""

    _REASONING_KEYWORDS = (
        "prove", "derive", "verify", "audit", "architecture", "algorithm",
        "compare", "analyze", "optimize", "tradeoff", "multi-step", "security",
    )
    _RAG_KEYWORDS = (
        "rag", "document", "policy", "how does", "cite", "knowledge",
        "according to", "guideline", "handbook", "manual", "reference",
    )
    _HIGH_RISK_DOMAINS = {"finance", "medical", "legal", "security", "compliance", "math"}

    def assess(
        self,
        prompt: str,
        context: dict[str, Any] | None = None,
        modalities: list[str] | None = None,
        risk_level: str | None = None,
        remaining_budget: float = 100.0,
    ) -> ComplexityAssessment:
        ctx = context or {}
        lower = prompt.lower()
        mods = {m.lower().strip() for m in (modalities or ctx.get("modalities") or [])}
        reasons: list[str] = []

        # Modality checks
        needs_vision = bool("vision" in mods or "image" in mods or any(k in lower for k in ("image", "screenshot", "chart", "diagram", "photo")))
        needs_audio = bool("audio" in mods or any(k in lower for k in ("audio", "transcript", "speech", "voice")))
        if needs_vision:
            reasons.append("Vision/image processing requested")
        if needs_audio:
            reasons.append("Audio/speech processing requested")

        # Tool check (arithmetic, ROI/CTR formula, JSON block, explicit flag)
        has_math_expr = bool(re.search(r"\d+(?:\.\d+)?\s*[+\-*/%]\s*\d+", prompt))
        needs_tool = bool(
            ctx.get("requires_tool", False)
            or has_math_expr
            or any(k in lower for k in ("calculate", "compute", "spend=", "revenue=", "verify json"))
        )
        if needs_tool:
            reasons.append("Deterministic tool execution required")

        # Retrieval check
        needs_retrieval = bool(
            ctx.get("requires_retrieval", False)
            or any(k in lower for k in self._RAG_KEYWORDS)
        )
        if needs_retrieval:
            reasons.append("Knowledge grounding (RAG) required")

        # Explicit or inferred complexity score
        if "complexity_estimate" in ctx and ctx["complexity_estimate"] is not None:
            base_score = float(ctx["complexity_estimate"])
        else:
            kw_hits = sum(1 for k in self._REASONING_KEYWORDS if k in lower)
            base_score = 0.18 + min(0.32, len(prompt) / 900.0) + min(0.35, kw_hits * 0.14)
            if needs_retrieval:
                base_score += 0.12
            if needs_tool:
                base_score += 0.10
            if needs_vision or needs_audio:
                base_score += 0.15

        domain = str(ctx.get("domain", "general")).lower()
        resolved_risk = (risk_level or ctx.get("risk_level") or ("high" if domain in self._HIGH_RISK_DOMAINS else "medium" if base_score >= 0.45 else "low")).lower()
        if resolved_risk == "high":
            base_score = max(base_score, 0.76)
            reasons.append(f"High-risk classification ({domain})")

        score = min(0.99, max(0.05, base_score))
        needs_verification = bool(resolved_risk == "high" or score >= 0.70 or ctx.get("requires_verification", False))

        if score < 0.35 and not needs_retrieval and not needs_vision and not needs_audio and not needs_verification:
            tier = "easy"
            budget_cap = min(remaining_budget, 0.005)
            reasons.append("Easy direct pathway sufficient (~120 ms)")
        elif score < 0.70 and not needs_verification:
            tier = "moderate"
            budget_cap = min(remaining_budget, 0.025)
            reasons.append("Moderate pathway with RAG/Tool + medium model (~600 ms)")
        else:
            tier = "high_risk"
            budget_cap = min(remaining_budget, 0.08)
            reasons.append("High-risk multi-component + verification pathway (~2.5 s)")

        return ComplexityAssessment(
            complexity_score=score,
            tier=tier,
            needs_retrieval=needs_retrieval,
            needs_vision=needs_vision,
            needs_audio=needs_audio,
            needs_tool=needs_tool,
            needs_verification=needs_verification,
            risk_level=resolved_risk,
            allocated_budget_usd=max(0.0, budget_cap),
            reasons=reasons,
        )


class ComputationalGraphPlanner:
    """Generates per-input DAG of models, retrievers, tools, multimodal preprocessors, and verifiers."""

    def build_plan(
        self,
        assessment: ComplexityAssessment,
        bandit_preferred_route_key: str | None = None,
        confidence_threshold: float = 0.72,
        latency_constraint_ms: float = 5000.0,
    ) -> ExecutionPlan:
        nodes: list[GraphNode] = [
            GraphNode(
                node_id="complexity",
                component_type="complexity_estimator",
                label="Complexity & Risk Estimator",
                estimated_cost=0.0,
                estimated_latency_ms=2.0,
            )
        ]
        edges: list[tuple[str, str]] = []
        upstream_ids: list[str] = ["complexity"]
        pre_nodes: list[str] = []

        if assessment.needs_vision or assessment.needs_audio:
            mod_label = "Vision + Audio Encoder" if (assessment.needs_vision and assessment.needs_audio) else ("Vision Encoder" if assessment.needs_vision else "Audio Transcriber")
            nodes.append(
                GraphNode(
                    node_id="multimodal",
                    component_type="vision_audio",
                    label=mod_label,
                    estimated_cost=0.0008,
                    estimated_latency_ms=140.0,
                )
            )
            edges.append(("complexity", "multimodal"))
            pre_nodes.append("multimodal")

        if assessment.needs_retrieval:
            nodes.append(
                GraphNode(
                    node_id="rag",
                    component_type="rag_retriever",
                    label="TF-IDF Knowledge Retriever",
                    estimated_cost=0.0005,
                    estimated_latency_ms=75.0,
                )
            )
            edges.append(("complexity", "rag"))
            pre_nodes.append("rag")

        if assessment.needs_tool:
            nodes.append(
                GraphNode(
                    node_id="tool",
                    component_type="external_tool",
                    label="Deterministic AST / ROI Tool",
                    estimated_cost=0.0002,
                    estimated_latency_ms=30.0,
                )
            )
            edges.append(("complexity", "tool"))
            pre_nodes.append("tool")

        # Determine primary model tier from complexity + bandit policy signal + latency SLA
        if assessment.tier == "easy" and latency_constraint_ms < 1200:
            model_tier = "small"
        elif assessment.tier == "easy":
            model_tier = "small" if bandit_preferred_route_key != "route-c-reasoning" else "medium"
        elif assessment.tier == "moderate":
            model_tier = "medium" if latency_constraint_ms >= 450 else "small"
        else:
            model_tier = "reasoning" if latency_constraint_ms >= 1200 else "medium"

        model_specs = {
            "small": ("Small Fast Model (Route A)", 0.0012, 115.0),
            "medium": ("Medium Balanced Model (Route B)", 0.0040, 480.0),
            "reasoning": ("Deep Reasoning Model (Route C)", 0.0120, 1450.0),
        }
        m_label, m_cost, m_lat = model_specs[model_tier]
        nodes.append(
            GraphNode(
                node_id="primary_model",
                component_type="model",
                label=m_label,
                model_tier=model_tier,
                estimated_cost=m_cost,
                estimated_latency_ms=m_lat,
            )
        )
        for src in (pre_nodes or upstream_ids):
            edges.append((src, "primary_model"))

        last_node = "primary_model"
        if assessment.needs_verification and latency_constraint_ms >= 1500:
            nodes.append(
                GraphNode(
                    node_id="verifier",
                    component_type="verifier",
                    label="Cross-Verification & Safety Gate (Route D)",
                    model_tier="verifier",
                    estimated_cost=0.0065,
                    estimated_latency_ms=720.0,
                )
            )
            edges.append(("primary_model", "verifier"))
            last_node = "verifier"

        nodes.append(
            GraphNode(
                node_id="confidence_gate",
                component_type="confidence_check",
                label="Confidence Check & Escalation Gate",
                estimated_cost=0.0,
                estimated_latency_ms=2.0,
            )
        )
        edges.append((last_node, "confidence_gate"))

        est_cost = sum(n.estimated_cost for n in nodes)
        est_latency = sum(n.estimated_latency_ms for n in nodes)
        return ExecutionPlan(
            tier=assessment.tier,
            primary_model_tier=model_tier,
            nodes=nodes,
            edges=edges,
            estimated_cost=est_cost,
            estimated_latency_ms=est_latency,
            confidence_threshold=confidence_threshold,
        )


def estimate_execution_confidence(
    assessment: ComplexityAssessment,
    model_tier: str,
    quality_score: float,
    rag_docs_count: int,
    tool_result: dict[str, Any] | None,
    verifier_passed: bool | None,
) -> tuple[float, list[str]]:
    """Compute calibrated confidence score [0..1] to decide early termination vs escalation."""
    reasons: list[str] = []
    conf = quality_score

    # Capability alignment checks
    if model_tier == "small" and assessment.complexity_score >= 0.50:
        conf -= 0.22
        reasons.append("Small model ran on moderate/high complexity input")
    if assessment.needs_retrieval and rag_docs_count == 0:
        conf -= 0.18
        reasons.append("Retrieval was required but zero documents grounded")
    if assessment.needs_tool and (not tool_result or not tool_result.get("success", False)):
        conf -= 0.20
        reasons.append("Required tool check failed or missing")
    if assessment.needs_verification and verifier_passed is not True:
        conf -= 0.25
        reasons.append("High-risk query lacks verified pass")
    if verifier_passed is True:
        conf += 0.08
        reasons.append("Independent verifier confirmed consistency")
    if tool_result and tool_result.get("success"):
        conf += 0.05
        reasons.append("Deterministic tool verified quantitative facts")

    conf = min(0.99, max(0.05, conf))
    return round(conf, 4), reasons
