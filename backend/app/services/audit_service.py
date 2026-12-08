from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models.orm import AuditLog


def record_audit_log(
    db: Session,
    organization_id: str | None,
    actor_id: str | None,
    action: str,
    resource: str,
    metadata: dict[str, Any] | None = None,
) -> AuditLog:
    entry = AuditLog(
        organization_id=organization_id,
        actor_id=actor_id,
        action=action,
        resource=resource,
        metadata_json=metadata or {},
    )
    db.add(entry)
    return entry
