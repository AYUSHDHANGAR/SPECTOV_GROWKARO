from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from PIL import Image, ImageDraw
from sqlalchemy.orm import Session

from app.api.v1.experiments import _serialize_experiment, get_org_experiment
from app.config import settings
from app.db.session import get_db
from app.dependencies import ActorContext, get_actor_context
from app.models.orm import Budget, Experiment, InferenceRoute
from app.schemas.api import RouteCreateRequest
from app.services.allocation_service import initialize_uniform_allocations, rebalance_uniform_allocations
from app.services.audit_service import record_audit_log
from app.services.budget_service import serialize_budget, to_money
from app.services.online_learning_service import ensure_bandit_states

router = APIRouter()


def _serialize_route(r: InferenceRoute) -> dict[str, Any]:
    return {
        "id": r.id,
        "organization_id": r.organization_id,
        "experiment_id": r.experiment_id,
        "route_key": r.route_key,
        "name": r.name,
        "provider": r.provider,
        "model": r.model,
        "route_type": r.route_type,
        "availability": r.availability,
        "is_fallback": r.is_fallback,
        "configuration": r.configuration,
        "cost_parameters": r.cost_parameters,
        "created_at": r.created_at.isoformat(),
    }


@router.get("/routes")
def list_routes(
    experiment_id: str | None = Query(default=None),
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    q = db.query(InferenceRoute).filter(InferenceRoute.organization_id == actor.organization.id)
    if experiment_id:
        get_org_experiment(db, actor.organization.id, experiment_id)
        q = q.filter(InferenceRoute.experiment_id == experiment_id)
    routes = q.order_by(InferenceRoute.created_at.asc()).all()
    return [_serialize_route(r) for r in routes]


@router.post("/routes", status_code=status.HTTP_201_CREATED)
def create_route(
    payload: RouteCreateRequest,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    exp = get_org_experiment(db, actor.organization.id, payload.experiment_id)
    cost_params = dict(payload.cost_parameters)
    cost_params.setdefault("estimated_cost", payload.estimated_cost)
    cost_params.setdefault("base_latency_ms", payload.base_latency_ms)

    route = InferenceRoute(
        organization_id=actor.organization.id,
        experiment_id=exp.id,
        route_key=payload.route_key,
        name=payload.name,
        provider=payload.provider,
        model=payload.model,
        route_type=payload.route_type,
        availability=payload.availability,
        is_fallback=payload.is_fallback,
        configuration=payload.configuration,
        cost_parameters=cost_params,
    )
    db.add(route)
    db.flush()
    ensure_bandit_states(db, exp, [route])
    initialize_uniform_allocations(db, exp, [route])
    record_audit_log(db, actor.organization.id, actor.user.user_id, "route.create", f"route:{route.id}")
    db.commit()
    db.refresh(route)
    return _serialize_route(route)


@router.patch("/routes/{route_id}/availability")
def update_route_availability(
    route_id: str,
    availability: str = Query(..., pattern="^(available|degraded|unavailable|circuit_open)$"),
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    route = (
        db.query(InferenceRoute)
        .filter(InferenceRoute.id == route_id, InferenceRoute.organization_id == actor.organization.id)
        .first()
    )
    if not route:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Route not found")
    route.availability = availability
    record_audit_log(db, actor.organization.id, actor.user.user_id, "route.availability", f"route:{route.id}", {"availability": availability})
    db.commit()
    db.refresh(route)
    return _serialize_route(route)


_ALLOWED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}

_SAMPLE_CREATIVE_PRESETS = [
    {
        "headline": "Flash Sale: 50% Off Growth Suite",
        "cta": "Claim 50% Off",
        "channel": "GrowKaro Hero Banner",
        "badge": "HOT OFFER",
        "bg_rgb": (17, 17, 17),
        "accent_rgb": (255, 199, 0),
        "expected_ctr": 0.082,
        "simulated_ctr": 0.38,
        "cpc_usd": 0.022,
    },
    {
        "headline": "Launch in 60 Seconds — Zero Setup",
        "cta": "Start Free Trial",
        "channel": "GrowKaro Inline Card",
        "badge": "FAST START",
        "bg_rgb": (22, 101, 52),
        "accent_rgb": (167, 243, 208),
        "expected_ctr": 0.068,
        "simulated_ctr": 0.28,
        "cpc_usd": 0.018,
    },
    {
        "headline": "Save 40% Ad Waste with Thompson RL",
        "cta": "Optimize Now",
        "channel": "GrowKaro Feed Top",
        "badge": "AI ENGINE",
        "bg_rgb": (30, 58, 138),
        "accent_rgb": (147, 197, 253),
        "expected_ctr": 0.075,
        "simulated_ctr": 0.34,
        "cpc_usd": 0.020,
    },
    {
        "headline": "Creator Pro Bundle + Priority Support",
        "cta": "Upgrade Pro",
        "channel": "GrowKaro Sidebar Slot",
        "badge": "PRO BUNDLE",
        "bg_rgb": (124, 45, 18),
        "accent_rgb": (253, 186, 116),
        "expected_ctr": 0.044,
        "simulated_ctr": 0.14,
        "cpc_usd": 0.015,
    },
    {
        "headline": "Free Express Analytics Audit Inside",
        "cta": "Get Audit",
        "channel": "GrowKaro Sponsored",
        "badge": "FREE AUDIT",
        "bg_rgb": (88, 28, 135),
        "accent_rgb": (216, 180, 254),
        "expected_ctr": 0.052,
        "simulated_ctr": 0.19,
        "cpc_usd": 0.014,
    },
    {
        "headline": "Enterprise Multi-Channel Guarantee",
        "cta": "Book Demo",
        "channel": "GrowKaro Native",
        "badge": "ENTERPRISE",
        "bg_rgb": (51, 65, 85),
        "accent_rgb": (241, 245, 249),
        "expected_ctr": 0.031,
        "simulated_ctr": 0.09,
        "cpc_usd": 0.012,
    },
]


def _creatives_dir() -> Path:
    path = settings.upload_dir / "creatives"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _generate_sample_banner_png(preset: dict[str, Any], index: int) -> str:
    filename = f"sample-banner-{index + 1}-{uuid4().hex[:8]}.png"
    target = _creatives_dir() / filename
    img = Image.new("RGB", (800, 420), preset["bg_rgb"])
    draw = ImageDraw.Draw(img)
    accent = preset["accent_rgb"]
    # Bold neo-brutalist frame + geometric accent blocks
    draw.rectangle([18, 18, 782, 402], outline=accent, width=6)
    draw.rectangle([42, 46, 220, 92], fill=accent)
    draw.rectangle([520, 290, 745, 360], fill=accent)
    draw.ellipse([590, 56, 738, 204], outline=accent, width=6)
    draw.line([(42, 136), (520, 136)], fill=accent, width=4)
    draw.text((58, 62), preset["badge"], fill=preset["bg_rgb"])
    draw.text((44, 170), preset["headline"][:46], fill=(255, 255, 255))
    draw.text((44, 212), f"Slot #{index + 1} - {preset['channel']}", fill=accent)
    draw.text((44, 254), "GrowKaro Live Adaptive Banner", fill=(210, 214, 220))
    draw.text((555, 317), preset["cta"], fill=preset["bg_rgb"])
    img.save(target, format="PNG")
    return f"/uploads/creatives/{filename}"


def _resolve_showcase_experiment(
    db: Session,
    actor: ActorContext,
    experiment_id: str | None,
    campaign_name: str,
    algorithm: str,
    total_budget: float,
) -> tuple[Experiment, Budget]:
    if experiment_id:
        exp = get_org_experiment(db, actor.organization.id, experiment_id)
        budget = db.query(Budget).filter(Budget.experiment_id == exp.id).first()
        if not budget:
            tot = to_money(total_budget)
            budget = Budget(
                organization_id=actor.organization.id,
                experiment_id=exp.id,
                total_budget=tot,
                daily_budget=to_money(max(1.0, float(tot) * 0.25)),
                remaining_amount=tot,
                currency=settings.default_currency,
                budget_mode="automatic",
            )
            db.add(budget)
            db.flush()
        return exp, budget

    tot = to_money(max(10.0, total_budget))
    exp = Experiment(
        organization_id=actor.organization.id,
        created_by=actor.user.user_id,
        name=campaign_name,
        domain="live_ads",
        mode="live_online",
        algorithm=algorithm,
        status="running",
        checkpoint_interval=5,
        auto_optimize=True,
        configuration={"showcase": True, "warmup_ab_rounds": 15, "target_rl_algorithm": algorithm},
    )
    db.add(exp)
    db.flush()
    budget = Budget(
        organization_id=actor.organization.id,
        experiment_id=exp.id,
        total_budget=tot,
        daily_budget=to_money(max(5.0, float(tot) * 0.25)),
        remaining_amount=tot,
        per_request_cost_limit=to_money(5.0),
        currency=settings.default_currency,
        budget_mode="automatic",
    )
    db.add(budget)
    db.flush()
    return exp, budget


def _register_creative_routes(
    db: Session,
    exp: Experiment,
    actor: ActorContext,
    items: list[dict[str, Any]],
    replace_existing: bool,
) -> list[InferenceRoute]:
    if replace_existing:
        db.query(InferenceRoute).filter(InferenceRoute.experiment_id == exp.id).update(
            {"availability": "unavailable"}, synchronize_session=False
        )

    created_routes: list[InferenceRoute] = []
    for idx, item in enumerate(items):
        route = InferenceRoute(
            organization_id=actor.organization.id,
            experiment_id=exp.id,
            route_key=f"ad-img-{idx + 1}-{uuid4().hex[:6]}",
            name=str(item["headline"])[:180],
            provider="ad_network",
            model="visual-banner-v1",
            route_type="ad_creative",
            availability="available",
            is_fallback=(idx == len(items) - 1),
            configuration={
                "image_url": item["image_url"],
                "headline": item["headline"],
                "cta": item["cta"],
                "channel": item["channel"],
                "expected_ctr": float(item["expected_ctr"]),
                "simulated_ctr": float(item["simulated_ctr"]),
                "target_intent": float(item.get("target_intent", 0.55)),
                "creative_index": idx + 1,
            },
            cost_parameters={
                "estimated_cost": float(item["cpc_usd"]),
                "cpc_usd": float(item["cpc_usd"]),
                "base_latency_ms": 65.0,
            },
        )
        db.add(route)
        created_routes.append(route)
    db.flush()

    active_routes = (
        db.query(InferenceRoute)
        .filter(InferenceRoute.experiment_id == exp.id, InferenceRoute.availability == "available")
        .order_by(InferenceRoute.created_at.asc())
        .all()
    )
    cfg = dict(exp.configuration or {})
    cfg["showcase"] = True
    cfg["warmup_ab_rounds"] = max(5, len(active_routes) * 3)
    cfg.setdefault("target_rl_algorithm", exp.algorithm)
    exp.configuration = cfg
    ensure_bandit_states(db, exp, active_routes)
    rebalance_uniform_allocations(db, exp, active_routes)
    record_audit_log(
        db,
        actor.organization.id,
        actor.user.user_id,
        "ad_showcase.creatives_registered",
        f"experiment:{exp.id}",
        {"count": len(created_routes), "replace_existing": replace_existing},
    )
    db.commit()
    for r in created_routes:
        db.refresh(r)
    return created_routes


@router.post("/ad-showcase/upload", status_code=status.HTTP_201_CREATED)
async def upload_ad_showcase_creatives(
    files: list[UploadFile] = File(...),
    campaign_name: str = Form(default="GrowKaro Live Ad Image Showcase"),
    algorithm: str = Form(default="thompson_sampling"),
    total_budget: float = Form(default=500.0),
    experiment_id: str | None = Form(default=None),
    replace_existing: bool = Form(default=True),
    metadata_json: str = Form(default="[]"),
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if not files or len(files) > 12:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Upload between 1 and 12 ad images (5 to 10 recommended for multi-arm CTR optimization).",
        )

    try:
        meta_list = json.loads(metadata_json) if metadata_json else []
    except json.JSONDecodeError:
        meta_list = []

    creatives_dir = _creatives_dir()
    items: list[dict[str, Any]] = []
    for idx, up in enumerate(files):
        orig_name = up.filename or f"banner_{idx + 1}.png"
        ext = Path(orig_name).suffix.lower()
        if ext not in _ALLOWED_IMAGE_EXTS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported image format '{ext}'. Allowed: png, jpg, jpeg, webp, gif, svg.",
            )
        raw = await up.read()
        if not raw:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Uploaded file '{orig_name}' is empty.")
        if len(raw) > 10 * 1024 * 1024:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"File '{orig_name}' exceeds 10 MB limit.")

        safe_filename = f"ad-{uuid4().hex[:12]}{ext}"
        (creatives_dir / safe_filename).write_bytes(raw)
        meta = meta_list[idx] if idx < len(meta_list) and isinstance(meta_list[idx], dict) else {}
        stem = Path(orig_name).stem.replace("_", " ").replace("-", " ").strip() or f"Creative #{idx + 1}"
        exp_ctr = float(meta.get("expected_ctr", round(0.035 + 0.008 * ((idx * 3) % 5), 3)))
        items.append(
            {
                "image_url": f"/uploads/creatives/{safe_filename}",
                "headline": str(meta.get("headline") or stem)[:140],
                "cta": str(meta.get("cta") or "Explore Offer")[:40],
                "channel": str(meta.get("channel") or "GrowKaro Live Feed")[:60],
                "expected_ctr": exp_ctr,
                "simulated_ctr": float(meta.get("simulated_ctr", min(0.45, max(0.08, exp_ctr * 3.8)))),
                "cpc_usd": float(meta.get("cpc_usd", 0.015)),
            }
        )

    exp, budget = _resolve_showcase_experiment(db, actor, experiment_id, campaign_name, algorithm, total_budget)
    created = _register_creative_routes(db, exp, actor, items, replace_existing=replace_existing)
    db.refresh(exp)
    db.refresh(budget)
    return {
        "experiment": _serialize_experiment(exp),
        "budget": serialize_budget(db, budget),
        "uploaded_count": len(created),
        "creatives": [_serialize_route(r) for r in created],
    }


@router.post("/ad-showcase/sample-creatives", status_code=status.HTTP_201_CREATED)
def create_sample_ad_showcase(
    campaign_name: str = Query(default="GrowKaro Live Ad Image Showcase"),
    algorithm: str = Query(default="thompson_sampling"),
    total_budget: float = Query(default=500.0),
    count: int = Query(default=6, ge=5, le=6),
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    items = []
    for idx, preset in enumerate(_SAMPLE_CREATIVE_PRESETS[:count]):
        image_url = _generate_sample_banner_png(preset, idx)
        items.append({**preset, "image_url": image_url})

    exp, budget = _resolve_showcase_experiment(db, actor, None, campaign_name, algorithm, total_budget)
    created = _register_creative_routes(db, exp, actor, items, replace_existing=True)
    db.refresh(exp)
    db.refresh(budget)
    return {
        "experiment": _serialize_experiment(exp),
        "budget": serialize_budget(db, budget),
        "uploaded_count": len(created),
        "creatives": [_serialize_route(r) for r in created],
    }
