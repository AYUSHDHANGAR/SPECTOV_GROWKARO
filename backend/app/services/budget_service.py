from __future__ import annotations

import threading
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.orm import Budget, BudgetLedger

_BUDGET_LOCK_MAP_GUARD = threading.Lock()
_EXPERIMENT_LOCKS: dict[str, threading.Lock] = {}

QUANT = Decimal("0.000001")


def _get_exp_lock(experiment_id: str) -> threading.Lock:
    with _BUDGET_LOCK_MAP_GUARD:
        lock = _EXPERIMENT_LOCKS.get(experiment_id)
        if lock is None:
            lock = threading.Lock()
            _EXPERIMENT_LOCKS[experiment_id] = lock
        return lock


def to_money(value: Decimal | float | int | str) -> Decimal:
    return Decimal(str(value)).quantize(QUANT, rounding=ROUND_HALF_UP)


def get_route_spend_map(db: Session, experiment_id: str) -> dict[str, Decimal]:
    """Sum net settled + currently reserved cost per route from budget_ledger."""
    rows = (
        db.query(
            BudgetLedger.route_id,
            BudgetLedger.transaction_type,
            func.sum(BudgetLedger.amount),
        )
        .filter(BudgetLedger.experiment_id == experiment_id, BudgetLedger.route_id.isnot(None))
        .group_by(BudgetLedger.route_id, BudgetLedger.transaction_type)
        .all()
    )
    totals: dict[str, Decimal] = {}
    for route_id, tx_type, amount in rows:
        if not route_id:
            continue
        amt = to_money(amount or 0)
        curr = totals.get(route_id, Decimal("0.000000"))
        if tx_type in ("reserve", "settle"):
            totals[route_id] = curr + amt
        elif tx_type in ("release", "refund"):
            totals[route_id] = max(Decimal("0.000000"), curr - amt)
    return totals


def reset_daily_if_needed(budget: Budget) -> None:
    today = datetime.now(timezone.utc).date()
    if budget.daily_reset_date < today:
        budget.daily_spent_amount = Decimal("0.000000")
        budget.daily_reset_date = today


def reserve_budget(
    db: Session,
    experiment_id: str,
    route_id: str,
    request_id: str,
    estimated_cost: Decimal,
    route_key: str | None = None,
    step_tag: str | None = None,
) -> tuple[bool, str, Decimal]:
    """Atomically reserve estimated cost for an incoming inference/ad request.

    Uses BOTH an in-process per-experiment mutex AND database row locking / conditional check
    so concurrent requests cannot overspend total_budget, daily_budget, or per_route_caps.
    """
    amount = to_money(max(Decimal("0.000000"), estimated_cost))
    lock = _get_exp_lock(experiment_id)
    with lock:
        query = db.query(Budget).filter(Budget.experiment_id == experiment_id)
        if db.bind and db.bind.dialect.name == "postgresql":
            query = query.with_for_update()
        budget = query.first()

        if not budget:
            return False, "budget_not_found", Decimal("0.000000")

        if budget.budget_mode == "paused":
            return False, "budget_paused", to_money(budget.remaining_amount)

        reset_daily_if_needed(budget)

        # Idempotency check (supports optional multi-hop escalation step tags)
        idem_key = f"reserve:{request_id}:{step_tag}" if step_tag else f"reserve:{request_id}"
        existing = (
            db.query(BudgetLedger)
            .filter(BudgetLedger.experiment_id == experiment_id, BudgetLedger.idempotency_key == idem_key)
            .first()
        )
        if existing:
            return True, "already_reserved", to_money(budget.remaining_amount)

        per_req_limit = to_money(budget.per_request_cost_limit)
        if per_req_limit > Decimal("0") and amount > per_req_limit:
            return False, "exceeds_per_request_cost_limit", to_money(budget.remaining_amount)

        remaining = to_money(budget.remaining_amount)
        if remaining < amount:
            return False, "total_budget_exhausted", remaining

        daily_used = to_money(budget.daily_spent_amount) + to_money(budget.reserved_amount)
        if daily_used + amount > to_money(budget.daily_budget):
            return False, "daily_budget_exhausted", remaining

        # Per-route spending cap check
        caps = budget.per_route_caps or {}
        route_cap = None
        if route_id in caps:
            route_cap = to_money(caps[route_id])
        elif route_key and route_key in caps:
            route_cap = to_money(caps[route_key])

        if route_cap is not None:
            route_spend = get_route_spend_map(db, experiment_id).get(route_id, Decimal("0.000000"))
            if route_spend + amount > route_cap:
                return False, "per_route_cap_exhausted", remaining

        new_remaining = remaining - amount
        budget.reserved_amount = to_money(budget.reserved_amount) + amount
        budget.remaining_amount = new_remaining
        budget.updated_at = datetime.now(timezone.utc)

        db.add(
            BudgetLedger(
                organization_id=budget.organization_id,
                experiment_id=experiment_id,
                route_id=route_id,
                request_id=request_id,
                transaction_type="reserve",
                amount=amount,
                balance_after=new_remaining,
                idempotency_key=idem_key,
                metadata_json={"route_key": route_key or ""},
            )
        )
        db.commit()
        return True, "reserved", new_remaining


def settle_budget(
    db: Session,
    experiment_id: str,
    route_id: str,
    request_id: str,
    reserved_amount: Decimal,
    actual_cost: Decimal,
) -> Decimal:
    """Atomically settle reserved funds into spent_amount and release any unused surplus."""
    reserved = to_money(max(Decimal("0"), reserved_amount))
    actual = to_money(max(Decimal("0"), actual_cost))
    lock = _get_exp_lock(experiment_id)
    with lock:
        query = db.query(Budget).filter(Budget.experiment_id == experiment_id)
        if db.bind and db.bind.dialect.name == "postgresql":
            query = query.with_for_update()
        budget = query.first()
        if not budget:
            return Decimal("0.000000")

        idem_key = f"settle:{request_id}"
        if (
            db.query(BudgetLedger)
            .filter(BudgetLedger.experiment_id == experiment_id, BudgetLedger.idempotency_key == idem_key)
            .first()
        ):
            return to_money(budget.remaining_amount)

        reset_daily_if_needed(budget)

        # Cap extra overrun to remaining_amount so total_budget is never breached
        current_reserved = to_money(budget.reserved_amount)
        released_reserve = min(current_reserved, reserved)
        current_remaining = to_money(budget.remaining_amount)

        if actual <= released_reserve:
            refund = released_reserve - actual
            charged = actual
            new_remaining = current_remaining + refund
        else:
            overrun = actual - released_reserve
            extra = min(overrun, current_remaining)
            charged = released_reserve + extra
            new_remaining = current_remaining - extra

        budget.reserved_amount = max(Decimal("0.000000"), current_reserved - released_reserve)
        budget.spent_amount = to_money(budget.spent_amount) + charged
        budget.daily_spent_amount = to_money(budget.daily_spent_amount) + charged
        budget.remaining_amount = new_remaining
        budget.updated_at = datetime.now(timezone.utc)

        # Ledger entries: release reservation and record net settlement
        if released_reserve > Decimal("0"):
            db.add(
                BudgetLedger(
                    organization_id=budget.organization_id,
                    experiment_id=experiment_id,
                    route_id=route_id,
                    request_id=request_id,
                    transaction_type="release",
                    amount=released_reserve,
                    balance_after=current_remaining + released_reserve,
                    idempotency_key=f"release:{request_id}",
                    metadata_json={"reason": "settlement_release"},
                )
            )
        db.add(
            BudgetLedger(
                organization_id=budget.organization_id,
                experiment_id=experiment_id,
                route_id=route_id,
                request_id=request_id,
                transaction_type="settle",
                amount=charged,
                balance_after=new_remaining,
                idempotency_key=idem_key,
                metadata_json={"actual_requested": str(actual)},
            )
        )
        db.commit()
        return new_remaining


def release_budget_reservation(
    db: Session,
    experiment_id: str,
    route_id: str,
    request_id: str,
    reserved_amount: Decimal,
    reason: str = "execution_failed_release",
) -> Decimal:
    return settle_budget(db, experiment_id, route_id, request_id, reserved_amount, Decimal("0.000000"))


def serialize_budget(db: Session, budget: Budget) -> dict[str, Any]:
    total = to_money(budget.total_budget)
    spent = to_money(budget.spent_amount)
    reserved = to_money(budget.reserved_amount)
    remaining = to_money(budget.remaining_amount)
    daily = to_money(budget.daily_budget)
    daily_spent = to_money(budget.daily_spent_amount)
    route_spend = get_route_spend_map(db, budget.experiment_id)
    return {
        "experiment_id": budget.experiment_id,
        "total_budget": float(total),
        "daily_budget": float(daily),
        "spent_amount": float(spent),
        "reserved_amount": float(reserved),
        "remaining_amount": float(remaining),
        "daily_spent_amount": float(daily_spent),
        "daily_remaining_amount": float(max(Decimal("0.000000"), daily - daily_spent - reserved)),
        "utilization_pct": round(float(spent / total * 100) if total > 0 else 0.0, 2),
        "per_request_cost_limit": float(to_money(budget.per_request_cost_limit)),
        "per_route_caps": budget.per_route_caps or {},
        "route_spend": {k: float(v) for k, v in route_spend.items()},
        "min_exploration_pct": float(budget.min_exploration_pct),
        "max_route_allocation_pct": float(budget.max_route_allocation_pct),
        "currency": budget.currency,
        "budget_mode": budget.budget_mode,
        "updated_at": budget.updated_at.isoformat() if budget.updated_at else None,
    }
