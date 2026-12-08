from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def generate_uuid() -> str:
    return str(uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class UserProfile(Base):
    __tablename__ = "users_profiles"

    user_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=generate_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(32), default="operator")
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    default_organization_id: Mapped[str | None] = mapped_column(Uuid(as_uuid=False), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    memberships: Mapped[list["OrganizationMember"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=generate_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users_profiles.user_id", ondelete="RESTRICT"))
    name: Mapped[str] = mapped_column(String(180))
    slug: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    plan: Mapped[str] = mapped_column(String(32), default="pro")
    status: Mapped[str] = mapped_column(String(32), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    members: Mapped[list["OrganizationMember"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan"
    )
    experiments: Mapped[list["Experiment"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan"
    )


class OrganizationMember(Base):
    __tablename__ = "organization_members"

    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users_profiles.user_id", ondelete="CASCADE"), primary_key=True
    )
    role: Mapped[str] = mapped_column(String(32), default="operator")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    organization: Mapped[Organization] = relationship(back_populates="members")
    user: Mapped[UserProfile] = relationship(back_populates="memberships")


class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    created_by: Mapped[str | None] = mapped_column(
        ForeignKey("users_profiles.user_id", ondelete="SET NULL"), nullable=True
    )
    filename: Mapped[str] = mapped_column(String(255))
    stored_path: Mapped[str] = mapped_column(String(500))
    dataset_type: Mapped[str] = mapped_column(String(40), default="binary_ctr")
    rows: Mapped[int] = mapped_column(Integer)
    columns: Mapped[int] = mapped_column(Integer)
    ad_columns: Mapped[list[str]] = mapped_column(JSON)
    reward_column: Mapped[str | None] = mapped_column(String(120), nullable=True)
    statistics: Mapped[dict] = mapped_column(JSON)
    validation_status: Mapped[str] = mapped_column(String(40), default="valid")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Experiment(Base):
    __tablename__ = "experiments"
    __table_args__ = (
        Index("idx_experiments_org_status_orm", "organization_id", "status"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    created_by: Mapped[str | None] = mapped_column(
        ForeignKey("users_profiles.user_id", ondelete="SET NULL"), nullable=True
    )
    dataset_id: Mapped[str | None] = mapped_column(
        ForeignKey("datasets.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(180))
    domain: Mapped[str] = mapped_column(String(32), default="ai_inference")
    mode: Mapped[str] = mapped_column(String(32), default="live_online")
    algorithm: Mapped[str] = mapped_column(String(64), default="contextual_thompson_sampling")
    configuration: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(32), default="draft")
    policy_version: Mapped[int] = mapped_column(Integer, default=1)
    allocation_version: Mapped[int] = mapped_column(Integer, default=1)
    observations_count: Mapped[int] = mapped_column(Integer, default=0)
    last_checkpoint_obs: Mapped[int] = mapped_column(Integer, default=0)
    checkpoint_interval: Mapped[int] = mapped_column(Integer, default=25)
    auto_optimize: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    organization: Mapped[Organization] = relationship(back_populates="experiments")
    routes: Mapped[list["InferenceRoute"]] = relationship(back_populates="experiment", cascade="all, delete-orphan")
    budget: Mapped["Budget | None"] = relationship(back_populates="experiment", uselist=False, cascade="all, delete-orphan")


class InferenceRoute(Base):
    __tablename__ = "inference_routes"
    __table_args__ = (
        UniqueConstraint("organization_id", "experiment_id", "route_key", name="uq_route_org_exp_key"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    experiment_id: Mapped[str | None] = mapped_column(
        ForeignKey("experiments.id", ondelete="CASCADE"), nullable=True, index=True
    )
    route_key: Mapped[str] = mapped_column(String(80))
    name: Mapped[str] = mapped_column(String(180))
    provider: Mapped[str] = mapped_column(String(80))
    model: Mapped[str] = mapped_column(String(120))
    route_type: Mapped[str] = mapped_column(String(40))
    configuration: Mapped[dict] = mapped_column(JSON, default=dict)
    availability: Mapped[str] = mapped_column(String(32), default="available")
    cost_parameters: Mapped[dict] = mapped_column(JSON, default=dict)
    is_fallback: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    experiment: Mapped[Experiment | None] = relationship(back_populates="routes")


class InferenceRequest(Base):
    __tablename__ = "inference_requests"
    __table_args__ = (
        Index("idx_requests_exp_created_orm", "experiment_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    experiment_id: Mapped[str] = mapped_column(
        ForeignKey("experiments.id", ondelete="CASCADE"), index=True
    )
    execution_mode: Mapped[str] = mapped_column(String(40))
    query_context: Mapped[dict] = mapped_column(JSON, default=dict)
    prompt_hash: Mapped[str] = mapped_column(String(64))
    selected_route_id: Mapped[str] = mapped_column(ForeignKey("inference_routes.id", ondelete="RESTRICT"))
    policy_version: Mapped[int] = mapped_column(Integer)
    allocation_version: Mapped[int] = mapped_column(Integer)
    selection_reason: Mapped[dict] = mapped_column(JSON, default=dict)
    reserved_cost: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=Decimal("0.000000"))
    request_status: Mapped[str] = mapped_column(String(32), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    result: Mapped["InferenceResult | None"] = relationship(
        back_populates="request", uselist=False, cascade="all, delete-orphan"
    )


class InferenceResult(Base):
    __tablename__ = "inference_results"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=generate_uuid)
    request_id: Mapped[str] = mapped_column(
        ForeignKey("inference_requests.id", ondelete="CASCADE"), unique=True
    )
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    response_metadata: Mapped[dict] = mapped_column(JSON, default=dict)
    quality_score: Mapped[Decimal] = mapped_column(Numeric(8, 6))
    quality_source: Mapped[str] = mapped_column(String(48))
    latency_ms: Mapped[Decimal] = mapped_column(Numeric(12, 3))
    token_usage: Mapped[dict] = mapped_column(JSON, default=dict)
    actual_cost: Mapped[Decimal] = mapped_column(Numeric(14, 6))
    success: Mapped[bool] = mapped_column(Boolean)
    reward: Mapped[Decimal] = mapped_column(Numeric(10, 6))
    reward_components: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    request: Mapped[InferenceRequest] = relationship(back_populates="result")


class FeedbackEvent(Base):
    __tablename__ = "feedback_events"
    __table_args__ = (
        UniqueConstraint("experiment_id", "idempotency_key", name="uq_feedback_exp_idem"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    experiment_id: Mapped[str] = mapped_column(
        ForeignKey("experiments.id", ondelete="CASCADE"), index=True
    )
    request_id: Mapped[str] = mapped_column(
        ForeignKey("inference_requests.id", ondelete="CASCADE"), index=True
    )
    event_type: Mapped[str] = mapped_column(String(40))
    reward: Mapped[Decimal] = mapped_column(Numeric(10, 6))
    quality_score: Mapped[Decimal | None] = mapped_column(Numeric(8, 6), nullable=True)
    source: Mapped[str] = mapped_column(String(64))
    event_metadata: Mapped[dict] = mapped_column(JSON, default=dict)
    event_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    idempotency_key: Mapped[str] = mapped_column(String(128))


class BanditState(Base):
    __tablename__ = "bandit_state"
    __table_args__ = (
        UniqueConstraint("experiment_id", "route_id", "algorithm", name="uq_bandit_exp_route_algo"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    experiment_id: Mapped[str] = mapped_column(
        ForeignKey("experiments.id", ondelete="CASCADE"), index=True
    )
    route_id: Mapped[str] = mapped_column(
        ForeignKey("inference_routes.id", ondelete="CASCADE"), index=True
    )
    algorithm: Mapped[str] = mapped_column(String(64))
    state_json: Mapped[dict] = mapped_column(JSON)
    model_version: Mapped[int] = mapped_column(Integer, default=1)
    observations: Mapped[int] = mapped_column(Integer, default=0)
    cumulative_reward: Mapped[Decimal] = mapped_column(Numeric(16, 6), default=Decimal("0.000000"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class Budget(Base):
    __tablename__ = "budgets"
    __table_args__ = (
        CheckConstraint("total_budget >= 0", name="chk_total_budget_nonneg"),
        CheckConstraint("daily_budget >= 0", name="chk_daily_budget_nonneg"),
        CheckConstraint("spent_amount >= 0", name="chk_spent_nonneg"),
        CheckConstraint("reserved_amount >= 0", name="chk_reserved_nonneg"),
        CheckConstraint("remaining_amount >= 0", name="chk_remaining_nonneg"),
        CheckConstraint(
            "spent_amount + reserved_amount <= total_budget + 0.000001",
            name="chk_budget_never_overspent",
        ),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    experiment_id: Mapped[str] = mapped_column(
        ForeignKey("experiments.id", ondelete="CASCADE"), unique=True
    )
    total_budget: Mapped[Decimal] = mapped_column(Numeric(14, 6))
    daily_budget: Mapped[Decimal] = mapped_column(Numeric(14, 6))
    spent_amount: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=Decimal("0.000000"))
    reserved_amount: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=Decimal("0.000000"))
    remaining_amount: Mapped[Decimal] = mapped_column(Numeric(14, 6))
    daily_spent_amount: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=Decimal("0.000000"))
    daily_reset_date: Mapped[date] = mapped_column(Date, default=lambda: datetime.now(timezone.utc).date())
    per_request_cost_limit: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=Decimal("5.000000"))
    per_route_caps: Mapped[dict] = mapped_column(JSON, default=dict)
    min_exploration_pct: Mapped[Decimal] = mapped_column(Numeric(6, 4), default=Decimal("0.0500"))
    max_route_allocation_pct: Mapped[Decimal] = mapped_column(Numeric(6, 4), default=Decimal("0.7500"))
    currency: Mapped[str] = mapped_column(String(8), default="USD")
    budget_mode: Mapped[str] = mapped_column(String(24), default="automatic")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    experiment: Mapped[Experiment] = relationship(back_populates="budget")


class RouteAllocation(Base):
    __tablename__ = "route_allocations"
    __table_args__ = (
        UniqueConstraint("experiment_id", "route_id", "allocation_version", name="uq_alloc_exp_route_ver"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    experiment_id: Mapped[str] = mapped_column(
        ForeignKey("experiments.id", ondelete="CASCADE"), index=True
    )
    route_id: Mapped[str] = mapped_column(
        ForeignKey("inference_routes.id", ondelete="CASCADE")
    )
    allocation_percentage: Mapped[Decimal] = mapped_column(Numeric(7, 4))
    allocation_version: Mapped[int] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    effective_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class BudgetLedger(Base):
    __tablename__ = "budget_ledger"
    __table_args__ = (
        Index("idx_ledger_exp_created_orm", "experiment_id", "created_at"),
        Index(
            "idx_ledger_idempotency_orm",
            "experiment_id",
            "idempotency_key",
            unique=True,
            sqlite_where=text("idempotency_key IS NOT NULL"),
            postgresql_where=text("idempotency_key IS NOT NULL"),
        ),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    experiment_id: Mapped[str] = mapped_column(
        ForeignKey("experiments.id", ondelete="CASCADE"), index=True
    )
    route_id: Mapped[str | None] = mapped_column(
        ForeignKey("inference_routes.id", ondelete="SET NULL"), nullable=True
    )
    request_id: Mapped[str | None] = mapped_column(
        ForeignKey("inference_requests.id", ondelete="SET NULL"), nullable=True
    )
    transaction_type: Mapped[str] = mapped_column(String(32))
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 6))
    balance_after: Mapped[Decimal] = mapped_column(Numeric(14, 6))
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class OptimizationRun(Base):
    __tablename__ = "optimization_runs"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    experiment_id: Mapped[str] = mapped_column(
        ForeignKey("experiments.id", ondelete="CASCADE"), index=True
    )
    trigger_type: Mapped[str] = mapped_column(String(40))
    observations_processed: Mapped[int] = mapped_column(Integer)
    previous_allocation: Mapped[dict] = mapped_column(JSON)
    new_allocation: Mapped[dict] = mapped_column(JSON)
    policy_version: Mapped[int] = mapped_column(Integer)
    allocation_version: Mapped[int] = mapped_column(Integer)
    rationale: Mapped[str] = mapped_column(Text)
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class StaticExperimentRun(Base):
    __tablename__ = "static_experiment_runs"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    experiment_id: Mapped[str] = mapped_column(
        ForeignKey("experiments.id", ondelete="CASCADE"), index=True
    )
    dataset_id: Mapped[str | None] = mapped_column(
        ForeignKey("datasets.id", ondelete="SET NULL"), nullable=True
    )
    algorithm: Mapped[str] = mapped_column(String(64))
    execution_mode: Mapped[str] = mapped_column(String(32))
    total_reward: Mapped[Decimal] = mapped_column(Numeric(16, 6))
    ctr_or_mean_reward: Mapped[Decimal] = mapped_column(Numeric(10, 6))
    regret: Mapped[Decimal] = mapped_column(Numeric(16, 6))
    best_arm: Mapped[str] = mapped_column(String(120))
    budget_allocation: Mapped[list[dict]] = mapped_column(JSON, default=list)
    insights: Mapped[list[str]] = mapped_column(JSON, default=list)
    payload: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str | None] = mapped_column(
        ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    actor_id: Mapped[str | None] = mapped_column(
        ForeignKey("users_profiles.user_id", ondelete="SET NULL"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(120))
    resource: Mapped[str] = mapped_column(String(180))
    metadata_json: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class GraphExecutionTrace(Base):
    __tablename__ = "graph_execution_traces"
    __table_args__ = (
        Index("idx_graph_traces_exp_created_orm", "experiment_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    experiment_id: Mapped[str] = mapped_column(
        ForeignKey("experiments.id", ondelete="CASCADE"), index=True
    )
    request_id: Mapped[str] = mapped_column(
        ForeignKey("inference_requests.id", ondelete="CASCADE"), unique=True
    )
    tier: Mapped[str] = mapped_column(String(24))
    complexity_score: Mapped[Decimal] = mapped_column(Numeric(6, 4))
    primary_model_tier: Mapped[str] = mapped_column(String(24))
    confidence_score: Mapped[Decimal] = mapped_column(Numeric(6, 4))
    confidence_threshold: Mapped[Decimal] = mapped_column(Numeric(6, 4))
    escalations_count: Mapped[int] = mapped_column(Integer, default=0)
    termination_reason: Mapped[str] = mapped_column(String(80))
    planned_nodes: Mapped[list[dict]] = mapped_column(JSON, default=list)
    execution_trace: Mapped[list[dict]] = mapped_column(JSON, default=list)
    total_latency_ms: Mapped[Decimal] = mapped_column(Numeric(12, 3), default=Decimal("0.000"))
    total_cost: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=Decimal("0.000000"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class LiveCtrAutomationEvent(Base):
    __tablename__ = "live_ctr_automation_events"
    __table_args__ = (
        Index("idx_ctr_events_exp_created_orm", "experiment_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=generate_uuid)
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    experiment_id: Mapped[str] = mapped_column(
        ForeignKey("experiments.id", ondelete="CASCADE"), index=True
    )
    trigger_type: Mapped[str] = mapped_column(String(64))
    winning_route_key: Mapped[str] = mapped_column(String(80))
    winning_ctr_or_quality: Mapped[Decimal] = mapped_column(Numeric(8, 4))
    ctr_lift_pct: Mapped[Decimal] = mapped_column(Numeric(8, 2), default=Decimal("0.00"))
    action_taken: Mapped[str] = mapped_column(Text)
    budget_snapshot: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
