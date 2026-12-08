from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
from typing import Any

import pandas as pd
from docx import Document as DocxDocument
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from app.config import settings
from app.db.session import get_db
from app.dependencies import ActorContext, get_actor_context
from app.ml.simulation import (
    compare_static_algorithms,
    get_static_model,
    run_self_optimizing_graph_benchmark,
    run_synthetic_routing_benchmark,
)
from app.models.orm import (
    Budget,
    Dataset,
    Experiment,
    FeedbackEvent,
    InferenceRequest,
    InferenceResult,
    InferenceRoute,
    StaticExperimentRun,
)
from app.schemas.api import (
    ExperimentCreateRequest,
    ExperimentUpdateRequest,
    StaticRunRequest,
)
from app.services.allocation_service import initialize_uniform_allocations
from app.services.analytics_service import build_experiment_analytics
from app.services.audit_service import record_audit_log
from app.services.auto_stream_service import stop_auto_stream
from app.services.budget_service import to_money
from app.services.dataset_service import (
    compute_rank_budget_allocation,
    dataset_statistics,
    generate_static_insights,
    load_dataset,
    save_upload,
)
from app.services.inference_service import seed_default_routes_for_experiment
from app.services.online_learning_service import ensure_bandit_states

router = APIRouter()


def get_org_experiment(db: Session, organization_id: str, experiment_id: str) -> Experiment:
    exp = (
        db.query(Experiment)
        .filter(Experiment.id == experiment_id, Experiment.organization_id == organization_id)
        .first()
    )
    if not exp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experiment not found")
    return exp


def _serialize_experiment(exp: Experiment) -> dict[str, Any]:
    return {
        "id": exp.id,
        "organization_id": exp.organization_id,
        "dataset_id": exp.dataset_id,
        "name": exp.name,
        "domain": exp.domain,
        "mode": exp.mode,
        "algorithm": exp.algorithm,
        "status": exp.status,
        "policy_version": exp.policy_version,
        "allocation_version": exp.allocation_version,
        "observations_count": exp.observations_count,
        "checkpoint_interval": exp.checkpoint_interval,
        "auto_optimize": exp.auto_optimize,
        "configuration": exp.configuration,
        "created_at": exp.created_at.isoformat(),
        "updated_at": exp.updated_at.isoformat() if exp.updated_at else None,
        "completed_at": exp.completed_at.isoformat() if exp.completed_at else None,
    }


@router.post("/experiments", status_code=status.HTTP_201_CREATED)
def create_experiment(
    payload: ExperimentCreateRequest,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if payload.dataset_id:
        ds = (
            db.query(Dataset)
            .filter(Dataset.id == payload.dataset_id, Dataset.organization_id == actor.organization.id)
            .first()
        )
        if not ds:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found in organization")

    config = dict(payload.configuration)
    config["reward_weights"] = payload.reward_weights.model_dump()

    exp = Experiment(
        organization_id=actor.organization.id,
        created_by=actor.user.user_id,
        dataset_id=payload.dataset_id,
        name=payload.name,
        domain=payload.domain,
        mode=payload.mode,
        algorithm=payload.algorithm,
        configuration=config,
        status="running" if payload.mode == "live_online" else "draft",
        checkpoint_interval=payload.checkpoint_interval,
        auto_optimize=payload.auto_optimize,
    )
    db.add(exp)
    db.flush()

    budget = Budget(
        organization_id=actor.organization.id,
        experiment_id=exp.id,
        total_budget=to_money(payload.total_budget),
        daily_budget=to_money(payload.daily_budget),
        remaining_amount=to_money(payload.total_budget),
        per_request_cost_limit=to_money(payload.per_request_cost_limit),
        min_exploration_pct=payload.min_exploration_pct,
        max_route_allocation_pct=payload.max_route_allocation_pct,
        currency=payload.currency.upper(),
        budget_mode="automatic" if payload.auto_optimize else "manual",
    )
    db.add(budget)
    db.flush()

    routes: list[InferenceRoute] = []
    if payload.seed_default_routes and payload.mode == "live_online":
        routes = seed_default_routes_for_experiment(db, exp)
        initialize_uniform_allocations(db, exp, routes)
        ensure_bandit_states(db, exp, routes)

    record_audit_log(
        db,
        actor.organization.id,
        actor.user.user_id,
        "experiment.create",
        f"experiment:{exp.id}",
        {"mode": exp.mode, "domain": exp.domain, "algorithm": exp.algorithm},
    )
    db.commit()
    db.refresh(exp)
    return {
        **_serialize_experiment(exp),
        "routes_seeded": len(routes),
    }


@router.get("/experiments")
def list_experiments(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    q = db.query(Experiment).filter(Experiment.organization_id == actor.organization.id)
    total = q.count()
    items = q.order_by(Experiment.created_at.desc()).offset(offset).limit(limit).all()
    return {"total": total, "limit": limit, "offset": offset, "items": [_serialize_experiment(e) for e in items]}


@router.get("/experiments/{experiment_id}")
def get_experiment(
    experiment_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    return _serialize_experiment(exp)


@router.patch("/experiments/{experiment_id}")
def update_experiment(
    experiment_id: str,
    payload: ExperimentUpdateRequest,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    if payload.name is not None:
        exp.name = payload.name
    if payload.algorithm is not None:
        exp.algorithm = payload.algorithm
        exp_routes = (
            db.query(InferenceRoute)
            .filter(InferenceRoute.experiment_id == exp.id)
            .all()
        )
        if exp_routes:
            ensure_bandit_states(db, exp, exp_routes)
    if payload.mode is not None:
        exp.mode = payload.mode
    if payload.checkpoint_interval is not None:
        exp.checkpoint_interval = payload.checkpoint_interval
    if payload.auto_optimize is not None:
        exp.auto_optimize = payload.auto_optimize
    if payload.configuration is not None:
        merged = dict(exp.configuration or {})
        merged.update(payload.configuration)
        exp.configuration = merged
    exp.updated_at = datetime.now(timezone.utc)
    record_audit_log(db, actor.organization.id, actor.user.user_id, "experiment.update", f"experiment:{exp.id}")
    db.commit()
    db.refresh(exp)
    return _serialize_experiment(exp)


def _transition_experiment(
    db: Session,
    actor: ActorContext,
    experiment_id: str,
    target_status: str,
    action_name: str,
) -> dict[str, Any]:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    exp.status = target_status
    exp.updated_at = datetime.now(timezone.utc)
    if target_status in ("stopped", "completed"):
        exp.completed_at = datetime.now(timezone.utc)
        stop_auto_stream(exp.id)
    elif target_status == "paused":
        stop_auto_stream(exp.id)
    record_audit_log(db, actor.organization.id, actor.user.user_id, action_name, f"experiment:{exp.id}")
    db.commit()
    db.refresh(exp)
    return _serialize_experiment(exp)


@router.post("/experiments/{experiment_id}/start")
def start_experiment(experiment_id: str, actor: ActorContext = Depends(get_actor_context), db: Session = Depends(get_db)):
    return _transition_experiment(db, actor, experiment_id, "running", "experiment.start")


@router.post("/experiments/{experiment_id}/pause")
def pause_experiment(experiment_id: str, actor: ActorContext = Depends(get_actor_context), db: Session = Depends(get_db)):
    return _transition_experiment(db, actor, experiment_id, "paused", "experiment.pause")


@router.post("/experiments/{experiment_id}/resume")
def resume_experiment(experiment_id: str, actor: ActorContext = Depends(get_actor_context), db: Session = Depends(get_db)):
    return _transition_experiment(db, actor, experiment_id, "running", "experiment.resume")


@router.post("/experiments/{experiment_id}/stop")
def stop_experiment(experiment_id: str, actor: ActorContext = Depends(get_actor_context), db: Session = Depends(get_db)):
    return _transition_experiment(db, actor, experiment_id, "stopped", "experiment.stop")


# --- Static Experiment & GrowKaro Historical Replay Endpoints ---
@router.post("/static/datasets/upload")
async def upload_static_dataset(
    file: UploadFile = File(...),
    allow_continuous: bool = Query(default=False),
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    stored_path = await save_upload(file)
    try:
        frame = load_dataset(stored_path, allow_continuous=allow_continuous)
    except ValueError as err:
        stored_path.unlink(missing_ok=True)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(err)) from err

    stats = dataset_statistics(frame)
    ds = Dataset(
        organization_id=actor.organization.id,
        created_by=actor.user.user_id,
        filename=file.filename or stored_path.name,
        stored_path=str(stored_path),
        dataset_type="continuous_reward" if allow_continuous else "binary_ctr",
        rows=int(frame.shape[0]),
        columns=int(frame.shape[1]),
        ad_columns=[str(c) for c in frame.columns],
        statistics=stats,
        validation_status="valid",
    )
    db.add(ds)
    record_audit_log(db, actor.organization.id, actor.user.user_id, "dataset.upload", f"dataset:{ds.id}")
    db.commit()
    db.refresh(ds)
    return {
        "id": ds.id,
        "filename": ds.filename,
        "dataset_type": ds.dataset_type,
        "rows": ds.rows,
        "columns": ds.columns,
        "ad_columns": ds.ad_columns,
        "statistics": ds.statistics,
        "created_at": ds.created_at.isoformat(),
    }


@router.get("/static/datasets")
def list_static_datasets(
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = (
        db.query(Dataset)
        .filter(Dataset.organization_id == actor.organization.id)
        .order_by(Dataset.created_at.desc())
        .all()
    )
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "dataset_type": d.dataset_type,
            "rows": d.rows,
            "columns": d.columns,
            "ad_columns": d.ad_columns,
            "statistics": d.statistics,
            "created_at": d.created_at.isoformat(),
        }
        for d in rows
    ]


def _resolve_static_frame(
    db: Session, organization_id: str, payload: StaticRunRequest
) -> tuple[pd.DataFrame, str, str | None]:
    if payload.dataset_id:
        ds = (
            db.query(Dataset)
            .filter(Dataset.id == payload.dataset_id, Dataset.organization_id == organization_id)
            .first()
        )
        if not ds:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found")
        frame = load_dataset(
            ds.stored_path,
            arm_columns=payload.arm_columns,
            allow_continuous=(ds.dataset_type != "binary_ctr"),
        )
        return frame, "historical_replay", ds.id

    if payload.use_builtin_dataset:
        builtin_csv = settings.datasets_dir / "advertisement_ctr_binary.csv"
        if not builtin_csv.exists():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Built-in GrowKaro dataset not found")
        frame = load_dataset(builtin_csv, arm_columns=payload.arm_columns)
        return frame, "historical_replay", None

    # Reproducible synthetic CTR matrix when no dataset is specified
    import numpy as np

    rng = np.random.default_rng(payload.seed)
    rates = [0.04, 0.08, 0.14, 0.09, 0.27, 0.03, 0.11, 0.19]
    mat = rng.binomial(1, rates, size=(payload.rounds, len(rates)))
    frame = pd.DataFrame(mat, columns=[f"Ad {i + 1}" for i in range(len(rates))])
    return frame, "synthetic_simulation", None


@router.post("/static/run")
def run_static_experiment(
    payload: StaticRunRequest,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        frame, exec_mode, ds_id = _resolve_static_frame(db, actor.organization.id, payload)
        result = get_static_model(
            payload.algorithm, parameters={"random_state": payload.seed}, execution_mode=exec_mode
        ).fit(frame).to_dict()
    except ValueError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err)) from err

    budget_split = compute_rank_budget_allocation(
        result,
        payload.total_budget,
        budget_algorithm=payload.budget_algorithm,
    )
    insights = generate_static_insights(result)

    exp_id = payload.experiment_id
    if exp_id:
        exp = get_org_experiment(db, actor.organization.id, exp_id)
    else:
        exp = Experiment(
            organization_id=actor.organization.id,
            created_by=actor.user.user_id,
            dataset_id=ds_id,
            name=f"Static {payload.algorithm.upper()} ({exec_mode})",
            domain="static_ad_ctr",
            mode="static_replay" if exec_mode == "historical_replay" else "synthetic_simulation",
            algorithm=payload.algorithm,
            status="completed",
            completed_at=datetime.now(timezone.utc),
        )
        db.add(exp)
        db.flush()

    run_row = StaticExperimentRun(
        organization_id=actor.organization.id,
        experiment_id=exp.id,
        dataset_id=ds_id,
        algorithm=result["algorithm"],
        execution_mode=exec_mode,
        total_reward=to_money(result["total_reward"]),
        ctr_or_mean_reward=to_money(result["ctr"]),
        regret=to_money(result["regret"]),
        best_arm=result["best_ad"],
        budget_allocation=budget_split,
        insights=insights,
        payload=result,
    )
    db.add(run_row)
    db.commit()
    db.refresh(run_row)

    return {
        "run_id": run_row.id,
        "experiment_id": exp.id,
        "execution_mode": exec_mode,
        "is_live_execution": False,
        "result": result,
        "budget_allocation": budget_split,
        "insights": insights,
    }


@router.post("/static/compare")
def compare_static_models(
    payload: StaticRunRequest,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        frame, exec_mode, _ = _resolve_static_frame(db, actor.organization.id, payload)
        results = compare_static_algorithms(
            frame,
            algorithms=payload.algorithms,
            execution_mode=exec_mode,
            parameters={"random_state": payload.seed},
        )
    except ValueError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err)) from err

    return {
        "execution_mode": exec_mode,
        "is_live_execution": False,
        "rows": int(frame.shape[0]),
        "arms": list(frame.columns),
        "comparisons": results,
    }


@router.get("/static/benchmark-suite")
def benchmark_suite(
    rounds: int = Query(default=300, ge=50, le=2000),
    budget_limit: float = Query(default=4.0, gt=0.1, le=100.0),
    seed: int = Query(default=42),
    _actor: ActorContext = Depends(get_actor_context),
) -> dict[str, Any]:
    return run_synthetic_routing_benchmark(rounds=rounds, budget_limit=budget_limit, seed=seed)


@router.get("/static/graph-benchmark")
def graph_architecture_benchmark(
    rounds: int = Query(default=300, ge=50, le=2000),
    budget_limit: float = Query(default=3.0, gt=0.1, le=100.0),
    seed: int = Query(default=42),
    _actor: ActorContext = Depends(get_actor_context),
) -> dict[str, Any]:
    return run_self_optimizing_graph_benchmark(rounds=rounds, budget_limit=budget_limit, seed=seed)


@router.get("/experiments/{experiment_id}/report.pdf")
def export_experiment_pdf(
    experiment_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    analytics = build_experiment_analytics(db, exp)

    buf = BytesIO()
    pdf = canvas.Canvas(buf, pagesize=letter)
    _w, h = letter
    y = h - 50
    pdf.setTitle(f"NeuroRoute Report - {exp.name}")
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(50, y, "NeuroRoute Experiment & Budget Report")
    y -= 26
    pdf.setFont("Helvetica", 10)
    pdf.drawString(50, y, f"Experiment: {exp.name}  |  Domain: {exp.domain}  |  Mode: {exp.mode}  |  Algo: {exp.algorithm}")
    y -= 16
    s = analytics["summary"]
    pdf.drawString(50, y, f"Requests: {s['total_requests']}  |  Avg Quality: {s['avg_quality']:.3f}  |  Avg Latency: {s['avg_latency_ms']:.1f} ms  |  Total Cost: ${s['total_cost']:.4f}")
    y -= 24

    if analytics["budget"]:
        b = analytics["budget"]
        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(50, y, "Budget Summary")
        y -= 16
        pdf.setFont("Helvetica", 10)
        pdf.drawString(50, y, f"Total: {b['currency']} {b['total_budget']:.2f} | Spent: {b['spent_amount']:.4f} | Reserved: {b['reserved_amount']:.4f} | Remaining: {b['remaining_amount']:.4f}")
        y -= 24

    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, y, "Route Performance & Allocations")
    y -= 18
    pdf.setFont("Helvetica", 9)
    for r in analytics["routes"]:
        pdf.drawString(
            50,
            y,
            f"{r['route_key']} ({r['route_type']}): alloc={r['allocation_pct']:.1f}% | reqs={r['requests']} | qual={r['avg_quality']:.3f} | cost=${r['total_cost']:.4f}",
        )
        y -= 15
        if y < 60:
            pdf.showPage()
            y = h - 50

    pdf.save()
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="neuroroute-{experiment_id}.pdf"'},
    )


@router.get("/experiments/{experiment_id}/report.tsv")
def export_experiment_tsv(
    experiment_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    analytics = build_experiment_analytics(db, exp)
    budget = analytics.get("budget") or {}
    route_spend = budget.get("route_spend") or {}
    total_budget = float(budget.get("total_budget") or 0.0)

    active_routes = sorted(
        [r for r in analytics["routes"] if r.get("availability") != "unavailable"],
        key=lambda r: (float(r.get("live_ctr_pct", 0.0)), int(r.get("clicks", 0)), float(r.get("allocation_pct", 0.0))),
        reverse=True,
    )

    lines = [
        "Section\tRankOrStep\tRouteKey\tCreativeOrName\tImpressions\tClicks\tLiveCTR_Pct\tAllocPct\tAllocatedBudgetUSD\tSpentUSD\tBudgetUtilization_Pct\tPromotionTier\tReward",
    ]
    for idx, r in enumerate(active_routes, start=1):
        alloc_pct = float(r.get("allocation_pct", 0.0))
        alloc_usd = total_budget * alloc_pct / 100.0
        spent_usd = float(route_spend.get(r["route_id"], r.get("total_cost", 0.0)))
        util_pct = (spent_usd / alloc_usd * 100.0) if alloc_usd > 0 else 0.0
        tier = (
            "TOP-1 CHAMPION (SCALE)"
            if idx == 1
            else ("TOP-2 RUNNER-UP (PROMOTE)" if idx == 2 else ("TOP-3 CONTENDER (TARGET)" if idx == 3 else "EXPLORATION / CAP"))
        )
        headline = str((r.get("configuration") or {}).get("headline") or r["name"]).replace("\t", " ")
        lines.append(
            f"CREATIVE_LEADERBOARD\t{idx}\t{r['route_key']}\t{headline}\t{r['requests']}\t{r.get('clicks', 0)}\t"
            f"{float(r.get('live_ctr_pct', 0.0)):.2f}\t{alloc_pct:.2f}\t{alloc_usd:.4f}\t{spent_usd:.6f}\t"
            f"{util_pct:.2f}\t{tier}\t{float(r.get('total_reward', 0.0)):.4f}"
        )

    rows = (
        db.query(InferenceRequest, InferenceResult)
        .outerjoin(InferenceResult, InferenceResult.request_id == InferenceRequest.id)
        .filter(InferenceRequest.experiment_id == exp.id)
        .order_by(InferenceRequest.created_at.asc())
        .all()
    )
    route_map = {r.id: r for r in db.query(InferenceRoute).filter(InferenceRoute.experiment_id == exp.id).all()}
    fb_clicks = {
        fb.request_id: bool((fb.event_metadata or {}).get("clicked") is True or float(fb.reward) >= 0.45)
        for fb in db.query(FeedbackEvent).filter(FeedbackEvent.experiment_id == exp.id).all()
    }
    for idx, (req, res) in enumerate(rows, start=1):
        ro = route_map.get(req.selected_route_id)
        rk = ro.route_key if ro else req.selected_route_id
        rn = (ro.name if ro else "").replace("\t", " ")
        clicked = "YES" if fb_clicks.get(req.id, False) else "NO"
        phase = (req.selection_reason or {}).get("phase", exp.mode) if isinstance(req.selection_reason, dict) else exp.mode
        cost_v = float(res.actual_cost) if res else 0.0
        rew_v = float(res.reward) if res else 0.0
        lines.append(
            f"IMPRESSION_LOG\t{idx}\t{rk}\t{rn}\t1\t{1 if clicked == 'YES' else 0}\t"
            f"{'100.00' if clicked == 'YES' else '0.00'}\t{(req.selection_reason or {}).get('allocation_pct', 0.0) if isinstance(req.selection_reason, dict) else 0.0}\t"
            f"{total_budget:.2f}\t{cost_v:.6f}\t0.00\t{phase}\t{rew_v:.4f}"
        )

    tsv_bytes = ("\n".join(lines) + "\n").encode("utf-8")
    return StreamingResponse(
        BytesIO(tsv_bytes),
        media_type="text/tab-separated-values; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="growkaro-live-report-{experiment_id[:8]}.tsv"'},
    )


@router.get("/experiments/{experiment_id}/report.docx")
def export_experiment_docx(
    experiment_id: str,
    actor: ActorContext = Depends(get_actor_context),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    exp = get_org_experiment(db, actor.organization.id, experiment_id)
    analytics = build_experiment_analytics(db, exp)
    budget = analytics.get("budget") or {}
    route_spend = budget.get("route_spend") or {}
    total_budget = float(budget.get("total_budget") or 0.0)
    summary = analytics["summary"]

    active_routes = sorted(
        [r for r in analytics["routes"] if r.get("availability") != "unavailable"],
        key=lambda r: (float(r.get("live_ctr_pct", 0.0)), int(r.get("clicks", 0)), float(r.get("allocation_pct", 0.0))),
        reverse=True,
    )
    total_clicks = sum(int(r.get("clicks", 0)) for r in active_routes)
    overall_ctr = (total_clicks / max(summary["total_requests"], 1)) * 100.0 if summary["total_requests"] else 0.0

    doc = DocxDocument()
    doc.add_heading(f"GROWKARO x NeuroRoute Live Campaign Report", 0)
    doc.add_paragraph(
        f"Campaign: {exp.name} | Algorithm: {exp.algorithm} | Domain: {exp.domain} | Observations: {exp.observations_count}"
    )
    doc.add_paragraph(
        f"Total Impressions: {summary['total_requests']} | Total Clicks: {total_clicks} | "
        f"Overall CTR: {overall_ctr:.2f}% | Budget Spent: ${float(budget.get('spent_amount', 0.0)):.4f} / ${total_budget:.2f} "
        f"({float(budget.get('utilization_pct', 0.0)):.2f}% utilized)"
    )

    doc.add_heading("Top-3 Ad Creatives Promotion Plan", level=1)
    top_tbl = doc.add_table(rows=1, cols=7)
    top_tbl.style = "Light Grid Accent 1"
    for idx, hdr in enumerate(["Rank", "Creative", "Impressions", "Clicks", "Live CTR %", "Allocated ($ / %)", "Spent ($) & Tier"]):
        top_tbl.rows[0].cells[idx].text = hdr

    for rank, r in enumerate(active_routes[:5], start=1):
        row_cells = top_tbl.add_row().cells
        alloc_pct = float(r.get("allocation_pct", 0.0))
        alloc_usd = total_budget * alloc_pct / 100.0
        spent_usd = float(route_spend.get(r["route_id"], r.get("total_cost", 0.0)))
        tier = "TOP-1 Champion" if rank == 1 else ("TOP-2 Scale" if rank == 2 else ("TOP-3 Target" if rank == 3 else "Guardrail"))
        headline = str((r.get("configuration") or {}).get("headline") or r["name"])
        row_cells[0].text = f"#{rank}"
        row_cells[1].text = headline
        row_cells[2].text = str(r["requests"])
        row_cells[3].text = str(r.get("clicks", 0))
        row_cells[4].text = f"{float(r.get('live_ctr_pct', 0.0)):.2f}%"
        row_cells[5].text = f"${alloc_usd:.2f} ({alloc_pct:.1f}%)"
        row_cells[6].text = f"${spent_usd:.4f} — {tier}"

    sweeps = analytics.get("ctr_automation_events") or []
    if sweeps:
        doc.add_heading("Recent Live CTR & Budget Sweeps", level=1)
        for ev in sweeps[:10]:
            doc.add_paragraph(
                f"[{ev['trigger_type']}] Winner: {ev['winning_route_key']} ({float(ev['winning_ctr_or_quality']):.2f}% CTR) — {ev['action_taken']}",
                style="List Bullet",
            )

    buf = BytesIO()
    doc.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="growkaro-live-report-{experiment_id[:8]}.docx"'},
    )
