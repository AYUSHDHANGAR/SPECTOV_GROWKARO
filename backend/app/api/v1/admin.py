from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies import ActorContext, require_admin
from app.models.orm import AuditLog, UserProfile
from app.services.analytics_service import get_organization_overview

router = APIRouter()


@router.get("/admin/overview")
def admin_overview(
    actor: ActorContext = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    overview = get_organization_overview(db, actor.organization.id)
    overview["organization"] = {
        "id": actor.organization.id,
        "name": actor.organization.name,
        "plan": actor.organization.plan,
    }
    return overview


@router.get("/admin/audit-logs")
def admin_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    actor: ActorContext = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    q = db.query(AuditLog, UserProfile).outerjoin(UserProfile, AuditLog.actor_id == UserProfile.user_id).filter(
        AuditLog.organization_id == actor.organization.id
    )
    total = q.count()
    rows = q.order_by(AuditLog.timestamp.desc()).offset(offset).limit(limit).all()
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": [
            {
                "id": log.id,
                "actor_id": log.actor_id,
                "actor_email": user.email if user else None,
                "action": log.action,
                "resource": log.resource,
                "metadata": log.metadata_json,
                "timestamp": log.timestamp.isoformat(),
            }
            for log, user in rows
        ],
    }
