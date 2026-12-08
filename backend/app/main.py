from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from decimal import Decimal
from uuid import uuid4

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1 import admin, analytics, auth, budgets, experiments, feedback, health, inference, routes
from app.config import settings
from app.db.session import Base, SessionLocal, get_engine
from app.middleware.security import SecurityAndTelemetryMiddleware
from app.models.orm import (
    Budget,
    Experiment,
    Organization,
    OrganizationMember,
    UserProfile,
)
from app.security.auth import hash_password, verify_password
from app.services.auto_stream_service import stop_all_streams
from app.services.workspace_service import seed_org_starter_experiments


def bootstrap_demo_workspace() -> None:
    """Create bootstrap admin user, workspace, and two live starter experiments if configured."""
    if not settings.default_admin_email or not settings.default_admin_password:
        return

    with SessionLocal() as db:
        email = settings.default_admin_email.lower()
        user = db.query(UserProfile).filter(UserProfile.email == email).first()
        if not user:
            uid = str(uuid4())
            oid = str(uuid4())
            user = UserProfile(
                user_id=uid,
                email=email,
                display_name=settings.default_admin_name,
                role="admin",
                password_hash=hash_password(settings.default_admin_password),
                default_organization_id=oid,
            )
            org = Organization(
                id=oid,
                owner_id=uid,
                name="GrowKaro x NeuroRoute Lab",
                slug="growkaro-neuroroute-lab",
                plan="enterprise",
                status="active",
            )
            db.add(user)
            db.flush()
            db.add(org)
            db.flush()
            db.add(OrganizationMember(organization_id=oid, user_id=uid, role="owner"))
            db.commit()
            db.refresh(org)
        else:
            if settings.environment == "development" and (
                not user.password_hash or not verify_password(settings.default_admin_password, user.password_hash)
            ):
                user.password_hash = hash_password(settings.default_admin_password)
                db.commit()
            org = db.query(Organization).filter(Organization.id == user.default_organization_id).first()

        if org:
            seed_org_starter_experiments(db, org, user)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=get_engine())
    bootstrap_demo_workspace()
    yield
    await stop_all_streams()


def create_app() -> FastAPI:
    app = FastAPI(
        title="NeuroRoute API",
        description="Adaptive AI Inference Routing, Live Advertisement Optimization, Budget Control & Online Learning Platform.",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(SecurityAndTelemetryMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_origin_regex=r"https://.*\.vercel\.app",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router, tags=["health"])
    app.include_router(auth.router, prefix="/api/v1", tags=["auth"])
    app.include_router(experiments.router, prefix="/api/v1", tags=["experiments"])
    app.include_router(routes.router, prefix="/api/v1", tags=["routes"])
    app.include_router(inference.router, prefix="/api/v1", tags=["inference"])
    app.include_router(feedback.router, prefix="/api/v1", tags=["feedback"])
    app.include_router(budgets.router, prefix="/api/v1", tags=["budgets"])
    app.include_router(analytics.router, prefix="/api/v1", tags=["analytics"])
    app.include_router(admin.router, prefix="/api/v1", tags=["admin"])

    creatives_dir = settings.upload_dir / "creatives"
    creatives_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads/creatives", StaticFiles(directory=str(creatives_dir)), name="uploaded_creatives")

    return app


app = create_app()
