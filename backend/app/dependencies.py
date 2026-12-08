from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.orm import Organization, OrganizationMember, UserProfile
from app.security.auth import decode_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


@dataclass(frozen=True)
class ActorContext:
    user: UserProfile
    organization: Organization
    membership_role: str


def _ensure_user_from_supabase_claims(db: Session, payload: dict) -> UserProfile | None:
    """Auto-provision local profile & personal org when a verified Supabase Auth JWT arrives."""
    if payload.get("provider") != "supabase":
        return None
    user_id = str(payload.get("sub") or "")
    email = str(payload.get("email") or "").strip().lower()
    if not user_id or not email:
        return None

    user = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if user:
        return user

    display_name = (
        (payload.get("user_metadata") or {}).get("display_name")
        or (payload.get("user_metadata") or {}).get("name")
        or email.split("@")[0]
    )
    role = "admin" if payload.get("role") == "service_role" else "operator"
    user = UserProfile(user_id=user_id, email=email, display_name=display_name, role=role)
    db.add(user)
    db.flush()

    slug_base = f"org-{user_id[:8]}"
    org = Organization(owner_id=user.user_id, name=f"{display_name}'s Workspace", slug=slug_base)
    db.add(org)
    db.flush()
    user.default_organization_id = org.id
    db.add(OrganizationMember(organization_id=org.id, user_id=user.user_id, role="owner"))
    db.commit()
    from app.services.workspace_service import seed_org_starter_experiments

    seed_org_starter_experiments(db, org, user)
    db.refresh(user)
    return user


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> UserProfile | None:
    if not token:
        return None
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    if payload.get("type") not in (None, "access"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Access token required")

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject")

    user = db.query(UserProfile).filter(UserProfile.user_id == str(user_id)).first()
    if not user:
        user = _ensure_user_from_supabase_claims(db, payload)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User profile not found")
    return user


def require_user(user: UserProfile | None = Depends(get_current_user)) -> UserProfile:
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    return user


def get_actor_context(
    user: UserProfile = Depends(require_user),
    x_organization_id: str | None = Header(default=None, alias="X-Organization-Id"),
    db: Session = Depends(get_db),
) -> ActorContext:
    """Resolve organization strictly server-side from verified user membership."""
    target_org_id = x_organization_id or user.default_organization_id

    if target_org_id:
        membership = (
            db.query(OrganizationMember, Organization)
            .join(Organization, Organization.id == OrganizationMember.organization_id)
            .filter(
                OrganizationMember.organization_id == target_org_id,
                OrganizationMember.user_id == user.user_id,
            )
            .first()
        )
        if not membership:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Organization access denied",
            )
        member, org = membership
        return ActorContext(user=user, organization=org, membership_role=member.role)

    membership = (
        db.query(OrganizationMember, Organization)
        .join(Organization, Organization.id == OrganizationMember.organization_id)
        .filter(OrganizationMember.user_id == user.user_id)
        .first()
    )
    if not membership:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No organization membership found")
    member, org = membership
    return ActorContext(user=user, organization=org, membership_role=member.role)


def require_admin(actor: ActorContext = Depends(get_actor_context)) -> ActorContext:
    if actor.user.role != "admin" and actor.membership_role not in ("owner", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin privilege required")
    return actor
