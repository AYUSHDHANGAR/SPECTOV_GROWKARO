from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import uuid4

from pydantic import AliasChoices, BaseModel, EmailStr, Field


# --- Auth & Profile ---
class SignupRequest(BaseModel):
    email: EmailStr
    name: str = Field(
        min_length=2,
        max_length=120,
        validation_alias=AliasChoices("name", "display_name"),
    )
    password: str = Field(min_length=8, max_length=128)
    organization_name: str | None = Field(default=None, max_length=160)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    role: str
    organization_id: str
    user: dict[str, Any]


# --- Experiments ---
class RewardWeightsSchema(BaseModel):
    w_quality: float = Field(default=0.60, ge=0.0, le=5.0)
    w_latency: float = Field(default=0.15, ge=0.0, le=5.0)
    w_cost: float = Field(default=0.20, ge=0.0, le=5.0)
    w_failure: float = Field(default=0.35, ge=0.0, le=5.0)
    max_latency_ms: float = Field(default=4000.0, gt=0.0)
    max_cost_usd: float = Field(default=0.05, gt=0.0)
    quality_threshold: float = Field(default=0.45, ge=0.0, le=1.0)


class ExperimentCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    domain: Literal["ai_inference", "live_ads", "static_ad_ctr"] = "ai_inference"
    mode: Literal["static_replay", "synthetic_simulation", "live_online"] = "live_online"
    algorithm: Literal[
        "thompson_sampling",
        "contextual_thompson_sampling",
        "ucb",
        "linucb",
        "epsilon_greedy",
        "softmax",
        "random_baseline",
        "fixed_route",
    ] = "contextual_thompson_sampling"
    dataset_id: str | None = None
    total_budget: Decimal = Field(default=Decimal("100.00"), ge=Decimal("0"))
    daily_budget: Decimal = Field(default=Decimal("25.00"), ge=Decimal("0"))
    per_request_cost_limit: Decimal = Field(default=Decimal("5.00"), ge=Decimal("0"))
    checkpoint_interval: int = Field(default=25, ge=1, le=1000)
    min_exploration_pct: Decimal = Field(default=Decimal("0.05"), ge=Decimal("0"), le=Decimal("0.4"))
    max_route_allocation_pct: Decimal = Field(default=Decimal("0.75"), gt=Decimal("0.1"), le=Decimal("1.0"))
    auto_optimize: bool = True
    currency: str = Field(default="USD", min_length=3, max_length=8)
    reward_weights: RewardWeightsSchema = Field(default_factory=RewardWeightsSchema)
    configuration: dict[str, Any] = Field(default_factory=dict)
    seed_default_routes: bool = True


class ExperimentUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=180)
    algorithm: str | None = None
    mode: Literal["static_replay", "synthetic_simulation", "live_online"] | None = None
    checkpoint_interval: int | None = Field(default=None, ge=1, le=1000)
    auto_optimize: bool | None = None
    configuration: dict[str, Any] | None = None


# --- Routes ---
class RouteCreateRequest(BaseModel):
    experiment_id: str
    route_key: str = Field(min_length=2, max_length=80)
    name: str = Field(min_length=2, max_length=180)
    provider: str = Field(default="deterministic_mock", max_length=80)
    model: str = Field(default="mock-small-v1", max_length=120)
    route_type: Literal[
        "direct_small", "rag", "reasoning", "reasoning_verified", "ad_creative", "fallback"
    ] = "direct_small"
    availability: Literal["available", "degraded", "unavailable", "circuit_open"] = "available"
    estimated_cost: float = Field(default=0.0015, ge=0.0)
    base_latency_ms: float = Field(default=300.0, ge=1.0)
    is_fallback: bool = False
    configuration: dict[str, Any] = Field(default_factory=dict)
    cost_parameters: dict[str, Any] = Field(default_factory=dict)


# --- Live Inference / Live Ad Routing ---
class InferenceQueryRequest(BaseModel):
    experiment_id: str
    prompt: str = Field(min_length=1, max_length=20000)
    context: dict[str, Any] = Field(default_factory=dict)
    reference_answer: str | None = Field(default=None, max_length=5000)
    preferred_route_key: str | None = None
    auto_feedback: bool = True
    modalities: list[str] = Field(default_factory=list)
    risk_level: Literal["low", "medium", "high"] | None = None
    confidence_threshold: float = Field(default=0.72, ge=0.1, le=0.99)
    max_escalations: int = Field(default=2, ge=0, le=3)
    enable_dynamic_graph: bool = True


class FeedbackCreateRequest(BaseModel):
    event_type: Literal[
        "auto_evaluation", "user_rating", "ad_click", "ad_conversion", "verifier_check", "manual_override"
    ] = "user_rating"
    quality_score: float | None = Field(default=None, ge=0.0, le=1.0)
    reward: float | None = Field(default=None, ge=-1.0, le=1.0)
    clicked: bool | None = None
    converted: bool | None = None
    source: str = Field(default="user_feedback", max_length=64)
    idempotency_key: str = Field(default_factory=lambda: f"fb-{uuid4().hex[:16]}", min_length=4, max_length=128)
    metadata: dict[str, Any] = Field(default_factory=dict)


# --- Budget & Allocation ---
class BudgetUpdateRequest(BaseModel):
    total_budget: Decimal | None = Field(default=None, ge=Decimal("0"))
    daily_budget: Decimal | None = Field(default=None, ge=Decimal("0"))
    per_request_cost_limit: Decimal | None = Field(default=None, ge=Decimal("0"))
    min_exploration_pct: Decimal | None = Field(default=None, ge=Decimal("0"), le=Decimal("0.4"))
    max_route_allocation_pct: Decimal | None = Field(default=None, gt=Decimal("0.1"), le=Decimal("1.0"))
    budget_mode: Literal["automatic", "manual", "paused"] | None = None
    per_route_caps: dict[str, float] | None = None


class AllocationOptimizeRequest(BaseModel):
    manual_allocations: dict[str, Decimal] | None = None
    rollback_version: int | None = None
    reason: str | None = Field(default=None, max_length=500)


# --- Static Experiments & Benchmarks ---
class StaticRunRequest(BaseModel):
    experiment_id: str | None = None
    dataset_id: str | None = None
    algorithm: str = "thompson_sampling"
    algorithms: list[str] | None = None
    budget_algorithm: str = "rank_weighted"
    reward_column: str | None = None
    arm_columns: list[str] | None = None
    total_budget: float = Field(default=1000.0, ge=0.0)
    rounds: int = Field(default=1000, ge=10, le=20000)
    seed: int = 42
    use_builtin_dataset: bool = False


class AutoStreamRequest(BaseModel):
    interval_seconds: float = Field(default=1.5, ge=0.3, le=30.0)
    max_steps: int = Field(default=100, ge=1, le=2000)
