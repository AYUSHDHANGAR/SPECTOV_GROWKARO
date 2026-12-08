from __future__ import annotations

import re
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies import ActorContext, get_actor_context
from app.models.orm import Organization, OrganizationMember, UserProfile
from app.schemas.api import LoginRequest, SignupRequest, TokenResponse
from app.security.auth import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.services.audit_service import record_audit_log
from app.services.workspace_service import seed_org_starter_experiments

router = APIRouter()


def _slugify(name: str, suffix: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "workspace"
    return f"{clean[:40]}-{suffix[:8]}"


@router.post("/auth/signup", response_model=TokenResponse)
def signup(payload: SignupRequest, db: Session = Depends(get_db)) -> TokenResponse:
    email = payload.email.lower()
    if db.query(UserProfile).filter(UserProfile.email == email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    user_id = str(uuid4())
    org_id = str(uuid4())
    org_name = payload.organization_name or f"{payload.name}'s Workspace"

    user = UserProfile(
        user_id=user_id,
        email=email,
        display_name=payload.name,
        role="operator",
        password_hash=hash_password(payload.password),
        default_organization_id=org_id,
    )
    org = Organization(
        id=org_id,
        owner_id=user_id,
        name=org_name,
        slug=_slugify(org_name, org_id),
        plan="pro",
        status="active",
    )
    member = OrganizationMember(organization_id=org_id, user_id=user_id, role="owner")

    db.add(user)
    db.flush()
    db.add(org)
    db.flush()
    db.add(member)
    db.flush()
    seed_org_starter_experiments(db, org, user)
    record_audit_log(db, org_id, user_id, "auth.signup", f"user:{user_id}", {"email": email})
    db.commit()

    return TokenResponse(
        access_token=create_access_token(user.user_id, {"role": user.role, "org_id": org.id}),
        refresh_token=create_refresh_token(user.user_id),
        role=user.role,
        organization_id=org.id,
        user={"user_id": user.user_id, "email": user.email, "display_name": user.display_name, "role": user.role},
    )


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.query(UserProfile).filter(UserProfile.email == payload.email.lower()).first()
    if not user or not user.password_hash or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    membership = (
        db.query(OrganizationMember)
        .filter(OrganizationMember.user_id == user.user_id)
        .first()
    )
    org_id = user.default_organization_id or (membership.organization_id if membership else "")
    record_audit_log(db, org_id or None, user.user_id, "auth.login", f"user:{user.user_id}")
    db.commit()

    return TokenResponse(
        access_token=create_access_token(user.user_id, {"role": user.role, "org_id": org_id}),
        refresh_token=create_refresh_token(user.user_id),
        role=user.role,
        organization_id=org_id,
        user={"user_id": user.user_id, "email": user.email, "display_name": user.display_name, "role": user.role},
    )


@router.post("/auth/logout")
def logout(actor: ActorContext = Depends(get_actor_context), db: Session = Depends(get_db)) -> dict[str, str]:
    record_audit_log(db, actor.organization.id, actor.user.user_id, "auth.logout", f"user:{actor.user.user_id}")
    db.commit()
    return {"status": "logged_out"}


@router.get("/me")
def get_me(actor: ActorContext = Depends(get_actor_context)) -> dict:
    return {
        "user_id": actor.user.user_id,
        "email": actor.user.email,
        "display_name": actor.user.display_name,
        "role": actor.user.role,
        "membership_role": actor.membership_role,
        "organization": {
            "id": actor.organization.id,
            "name": actor.organization.name,
            "slug": actor.organization.slug,
            "plan": actor.organization.plan,
        },
        "created_at": actor.user.created_at.isoformat(),
    }
