from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from app.db.session import Base, SessionLocal, get_engine, reconfigure_database
from app.models.orm import (
    Budget,
    Experiment,
    InferenceRequest,
    InferenceRoute,
    Organization,
    UserProfile,
)
from app.services.budget_service import reserve_budget, settle_budget


def test_concurrent_budget_reservations_never_overspend(tmp_path: Path) -> None:
    db_url = f"sqlite:///{(tmp_path / 'conc_budget.db').as_posix()}"
    reconfigure_database(db_url)
    Base.metadata.create_all(bind=get_engine())

    exp_id = str(uuid4())
    route_id = str(uuid4())
    org_id = str(uuid4())
    uid = str(uuid4())
    req_ids = [str(uuid4()) for _ in range(20)]

    with SessionLocal() as db:
        db.add(UserProfile(user_id=uid, email="conc@test.local", display_name="Conc", role="operator"))
        db.flush()
        db.add(Organization(id=org_id, owner_id=uid, name="Conc Org", slug="conc-org"))
        db.flush()
        db.add(
            Experiment(
                id=exp_id,
                organization_id=org_id,
                created_by=uid,
                name="Conc Exp",
                mode="live_online",
                algorithm="ucb",
            )
        )
        db.flush()
        db.add(
            InferenceRoute(
                id=route_id,
                organization_id=org_id,
                experiment_id=exp_id,
                route_key="route-c-reasoning",
                name="Route C",
                provider="deterministic_mock",
                model="mock-r",
                route_type="reasoning",
            )
        )
        db.flush()
        # Total budget = $1.00, per request cost = $0.15 -> max 6 requests can succeed (0.90), 7th MUST fail!
        db.add(
            Budget(
                organization_id=org_id,
                experiment_id=exp_id,
                total_budget=Decimal("1.000000"),
                daily_budget=Decimal("1.000000"),
                remaining_amount=Decimal("1.000000"),
                per_request_cost_limit=Decimal("0.500000"),
                budget_mode="automatic",
            )
        )
        for rid in req_ids:
            db.add(
                InferenceRequest(
                    id=rid,
                    organization_id=org_id,
                    experiment_id=exp_id,
                    execution_mode="deterministic_mock",
                    query_context={},
                    prompt_hash="hash",
                    selected_route_id=route_id,
                    policy_version=1,
                    allocation_version=1,
                )
            )
        db.commit()

    def worker(idx: int) -> bool:
        req_id = req_ids[idx]
        with SessionLocal() as db:
            ok, _reason, _rem = reserve_budget(
                db=db,
                experiment_id=exp_id,
                route_id=route_id,
                request_id=req_id,
                estimated_cost=Decimal("0.150000"),
                route_key="route-c-reasoning",
            )
            if ok:
                settle_budget(
                    db=db,
                    experiment_id=exp_id,
                    route_id=route_id,
                    request_id=req_id,
                    reserved_amount=Decimal("0.150000"),
                    actual_cost=Decimal("0.150000"),
                )
            return ok

    with ThreadPoolExecutor(max_workers=12) as pool:
        outcomes = list(pool.map(worker, range(20)))

    assert sum(1 for ok in outcomes if ok) == 6

    with SessionLocal() as db:
        budget = db.query(Budget).filter(Budget.experiment_id == exp_id).first()
        assert budget is not None
        assert Decimal(str(budget.spent_amount)) == Decimal("0.900000")
        assert Decimal(str(budget.reserved_amount)) == Decimal("0.000000")
        assert Decimal(str(budget.remaining_amount)) == Decimal("0.100000")
        assert Decimal(str(budget.spent_amount)) + Decimal(str(budget.reserved_amount)) <= Decimal(str(budget.total_budget))

    get_engine().dispose()
