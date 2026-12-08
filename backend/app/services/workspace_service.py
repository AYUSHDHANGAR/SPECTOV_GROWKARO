from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session

from app.config import settings
from app.models.orm import Budget, Experiment, Organization, UserProfile
from app.services.allocation_service import initialize_uniform_allocations
from app.services.inference_service import seed_default_routes_for_experiment
from app.services.online_learning_service import ensure_bandit_states


def seed_org_starter_experiments(db: Session, org: Organization, user: UserProfile) -> None:
    """Provision two private, org-isolated starter experiments for a newly created workspace."""
    if db.query(Experiment).filter(Experiment.organization_id == org.id).count() > 0:
        return

    starters = [
        {
            "name": "Live Adaptive AI Inference Router (Routes A-D)",
            "domain": "ai_inference",
            "algorithm": "contextual_thompson_sampling",
            "total_budget": Decimal("100.00"),
            "daily_budget": Decimal("25.00"),
        },
        {
            "name": "Live Advertisement Campaign & Budget Optimizer",
            "domain": "live_ads",
            "algorithm": "thompson_sampling",
            "total_budget": Decimal("500.00"),
            "daily_budget": Decimal("100.00"),
        },
    ]
    for spec in starters:
        exp = Experiment(
            organization_id=org.id,
            created_by=user.user_id,
            name=spec["name"],
            domain=spec["domain"],
            mode="live_online",
            algorithm=spec["algorithm"],
            status="running",
            checkpoint_interval=settings.default_checkpoint_interval,
            auto_optimize=True,
        )
        db.add(exp)
        db.flush()
        db.add(
            Budget(
                organization_id=org.id,
                experiment_id=exp.id,
                total_budget=spec["total_budget"],
                daily_budget=spec["daily_budget"],
                remaining_amount=spec["total_budget"],
                currency=settings.default_currency,
                budget_mode="automatic",
            )
        )
        db.flush()
        exp_routes = seed_default_routes_for_experiment(db, exp)
        initialize_uniform_allocations(db, exp, exp_routes)
        ensure_bandit_states(db, exp, exp_routes)
    db.commit()
