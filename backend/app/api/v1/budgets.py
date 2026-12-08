from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.v1.experiments import get_org_experiment
from app.db.session import get_db
from app.dependencies import ActorContext, get_actor_context
from app.models.orm import Budget, BudgetLedger, InferenceRoute, RouteAllocation
from app.schemas.api import AllocationOptimizeRequest, BudgetUpdateRequest
from app.services.allocation_service import run_optimization_checkpoint
from app.services.audit_service import record_audit_log
from app.services.budget_service import serialize_budget, to_money

router = APIRouter()


@router.get("/experiments/{experiment_id}/budget")
def get_experiment_budget(
    experiment_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    budget = db.query(Budget).filter(Budget.experiment_id == exp.id).first()
    if not budget:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Budget not found")
    return serialize_budget(db, budget)


@router.patch("/experiments/{experiment_id}/budget")
def update_experiment_budget(
    experiment_id: str,
    payload: BudgetUpdateRequest,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    budget = db.query(Budget).filter(Budget.experiment_id == exp.id).first()
    if not budget:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Budget not found")

    if payload.total_budget is not None:
        new_total = to_money(payload.total_budget)
        committed = to_money(budget.spent_amount) + to_money(budget.reserved_amount)
        if new_total < committed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot set total_budget below already committed amount ({committed})",
            )
        delta = new_total - to_money(budget.total_budget)
        budget.total_budget = new_total
        budget.remaining_amount = new_total - committed
        db.add(
            BudgetLedger(
                organization_id=actor.organization.id,
                experiment_id=exp.id,
                transaction_type="topup" if delta >= 0 else "cap_adjustment",
                amount=abs(delta),
                balance_after=budget.remaining_amount,
                metadata_json={"new_total_budget": str(new_total)},
            )
        )

    if payload.daily_budget is not None:
        budget.daily_budget = to_money(payload.daily_budget)
    if payload.per_request_cost_limit is not None:
        budget.per_request_cost_limit = to_money(payload.per_request_cost_limit)
    if payload.min_exploration_pct is not None:
        budget.min_exploration_pct = payload.min_exploration_pct
    if payload.max_route_allocation_pct is not None:
        budget.max_route_allocation_pct = payload.max_route_allocation_pct
    if payload.budget_mode is not None:
        budget.budget_mode = payload.budget_mode
        exp.auto_optimize = payload.budget_mode == "automatic"
    if payload.per_route_caps is not None:
        budget.per_route_caps = payload.per_route_caps

    budget.updated_at = datetime.now(timezone.utc)
    record_audit_log(db, actor.organization.id, actor.user.user_id, "budget.update", f"experiment:{exp.id}")
    db.commit()
    db.refresh(budget)
    return serialize_budget(db, budget)


@router.post("/experiments/{experiment_id}/allocation/optimize")
def optimize_allocation(
    experiment_id: str,
    payload: AllocationOptimizeRequest | None = None,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    req = payload or AllocationOptimizeRequest()
    try:
        opt_run = run_optimization_checkpoint(
            db=db,
            experiment_id=exp.id,
            trigger_type="manual",
            manual_allocations=req.manual_allocations,
            rollback_version=req.rollback_version,
            reason=req.reason,
        )
    except ValueError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err)) from err

    if not opt_run:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No routes available to optimize")

    record_audit_log(
        db,
        actor.organization.id,
        actor.user.user_id,
        "allocation.optimize",
        f"experiment:{exp.id}",
        {"allocation_version": opt_run.allocation_version, "trigger_type": opt_run.trigger_type},
    )
    db.commit()
    return {
        "optimization_run_id": opt_run.id,
        "experiment_id": exp.id,
        "trigger_type": opt_run.trigger_type,
        "allocation_version": opt_run.allocation_version,
        "policy_version": opt_run.policy_version,
        "previous_allocation": opt_run.previous_allocation,
        "new_allocation": opt_run.new_allocation,
        "rationale": opt_run.rationale,
        "metrics": opt_run.metrics,
        "created_at": opt_run.created_at.isoformat(),
    }


@router.get("/experiments/{experiment_id}/allocation/history")
def get_allocation_history(
    experiment_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    routes = {r.id: r for r in db.query(InferenceRoute).filter(InferenceRoute.experiment_id == exp.id).all()}
    rows = (
        db.query(RouteAllocation)
        .filter(RouteAllocation.experiment_id == exp.id)
        .order_by(RouteAllocation.allocation_version.desc(), RouteAllocation.effective_at.desc())
        .limit(200)
        .all()
    )
    return [
        {
            "allocation_version": r.allocation_version,
            "route_id": r.route_id,
            "route_key": routes[r.route_id].route_key if r.route_id in routes else r.route_id,
            "route_name": routes[r.route_id].name if r.route_id in routes else "",
            "allocation_percentage": float(r.allocation_percentage),
            "is_active": r.is_active,
            "effective_at": r.effective_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/experiments/{experiment_id}/ledger")
def get_budget_ledger(
    experiment_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    rows = (
        db.query(BudgetLedger)
        .filter(BudgetLedger.experiment_id == exp.id)
        .order_by(BudgetLedger.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": r.id,
            "route_id": r.route_id,
            "request_id": r.request_id,
            "transaction_type": r.transaction_type,
            "amount": float(r.amount),
            "balance_after": float(r.balance_after),
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
