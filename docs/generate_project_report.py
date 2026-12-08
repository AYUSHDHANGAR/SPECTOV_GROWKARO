from __future__ import annotations

import json
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Image as RLImage
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
PARENT_DIR = ROOT.parent
BENCH_JSON = ROOT / "experiments" / "benchmarks" / "latest_benchmark_results.json"
CHART_STATIC = ROOT / "docs" / "chart_static_replay.png"
CHART_ROUTING = ROOT / "docs" / "chart_routing_benchmark.png"
CHART_GRAPH = ROOT / "docs" / "chart_graph_benchmark.png"
CHART_ARCH = ROOT / "docs" / "chart_neuroroute_flow.png"

DOCX_OUT = ROOT / "docs" / "NeuroRoute_Complete_Project_Guide.docx"
PDF_OUT = ROOT / "docs" / "NeuroRoute_Complete_Project_Guide.pdf"


def generate_charts(bench: dict) -> None:
    """Render clean charts strictly from observed benchmark JSON output."""
    static_data = bench["static_growkaro_10k_replay"]
    algos = list(static_data.keys())
    ctrs = [static_data[a]["ctr_pct"] for a in algos]
    regrets = [static_data[a]["regret"] for a in algos]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 3.9), dpi=160)
    fig.patch.set_facecolor("#0b1220")
    for ax in (ax1, ax2):
        ax.set_facecolor("#111a2e")
        ax.tick_params(colors="#dbeafe", labelsize=8)
        ax.spines["bottom"].set_color("#334155")
        ax.spines["left"].set_color("#334155")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    ax1.bar(algos, ctrs, color=["#74f7b6", "#25d6ff", "#9b5cff", "#f8c45d", "#ff4ecd", "#94a3b8"])
    ax1.set_title("GrowKaro 10k x 10 Replay: CTR (%)", color="white", fontsize=10, fontweight="bold")
    ax1.set_ylabel("CTR (%)", color="#cbd5e1", fontsize=8)
    ax1.tick_params(axis="x", rotation=22)

    ax2.bar(algos, regrets, color=["#74f7b6", "#25d6ff", "#9b5cff", "#f8c45d", "#ff4ecd", "#94a3b8"])
    ax2.set_title("Cumulative Pseudo-Regret (Lower is Better)", color="white", fontsize=10, fontweight="bold")
    ax2.set_ylabel("Missed Clicks", color="#cbd5e1", fontsize=8)
    ax2.tick_params(axis="x", rotation=22)

    plt.tight_layout()
    plt.savefig(CHART_STATIC, facecolor=fig.get_facecolor())
    plt.close(fig)

    strats = bench["synthetic_inference_routing_benchmark"]["strategies"]
    names = [s["strategy"].replace("_", "\n") for s in strats]
    rewards = [s["cumulative_reward"] for s in strats]
    qualities = [s["avg_quality"] * 100.0 for s in strats]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0), dpi=160)
    fig.patch.set_facecolor("#0b1220")
    for ax in (ax1, ax2):
        ax.set_facecolor("#111a2e")
        ax.tick_params(colors="#dbeafe", labelsize=7.5)
        ax.spines["bottom"].set_color("#334155")
        ax.spines["left"].set_color("#334155")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    ax1.bar(names, rewards, color="#25d6ff")
    ax1.set_title("Synthetic Benchmark: Cumulative Reward", color="white", fontsize=10, fontweight="bold")
    ax1.set_ylabel("Net Multi-Objective Reward", color="#cbd5e1", fontsize=8)

    ax2.bar(names, qualities, color="#74f7b6")
    ax2.set_title("Synthetic Benchmark: Avg Quality (%)", color="white", fontsize=10, fontweight="bold")
    ax2.set_ylabel("Quality (%)", color="#cbd5e1", fontsize=8)
    ax2.set_ylim(0, 105)

    plt.tight_layout()
    plt.savefig(CHART_ROUTING, facecolor=fig.get_facecolor())
    plt.close(fig)

    graph_data = bench["self_optimizing_graph_benchmark"]
    g_pipes = graph_data["pipelines"]
    g_names = [p["pipeline"].replace("_", "\n") for p in g_pipes]
    g_qualities = [p["avg_quality"] * 100.0 for p in g_pipes]
    g_success = [p["success_rate"] * 100.0 for p in g_pipes]
    g_rewards = [p["cumulative_reward"] for p in g_pipes]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0), dpi=160)
    fig.patch.set_facecolor("#0b1220")
    for ax in (ax1, ax2):
        ax.set_facecolor("#111a2e")
        ax.tick_params(colors="#dbeafe", labelsize=7.5)
        ax.spines["bottom"].set_color("#334155")
        ax.spines["left"].set_color("#334155")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    ax1.bar(g_names, g_qualities, color=["#94a3b8", "#25d6ff", "#f8c45d", "#74f7b6"])
    ax1.set_title("Dynamic Graph vs Fixed: Avg Quality (%)", color="white", fontsize=9.5, fontweight="bold")
    ax1.set_ylabel("Quality (%)", color="#cbd5e1", fontsize=8)
    ax1.set_ylim(0, 105)

    ax2.bar(g_names, g_rewards, color=["#94a3b8", "#25d6ff", "#f8c45d", "#74f7b6"])
    ax2.axhline(0, color="#64748b", linewidth=0.8)
    ax2.set_title("Dynamic Graph vs Fixed: Cum. Reward", color="white", fontsize=9.5, fontweight="bold")
    ax2.set_ylabel("Cumulative Reward", color="#cbd5e1", fontsize=8)

    plt.tight_layout()
    plt.savefig(CHART_GRAPH, facecolor=fig.get_facecolor())
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10.5, 3.1), dpi=160)
    fig.patch.set_facecolor("#0b1220")
    ax.set_facecolor("#0b1220")
    ax.axis("off")

    boxes = [
        ("1. Input +\nComplexity Est.", "Score + Modalities\nRAG / Tool / Risk"),
        ("2. Graph Plan &\nBudget Reserve", "Small / Med+RAG\nHigh+Verifier"),
        ("3. Component\nExecution", "Vision/Audio, RAG\nAST Tool + LLM"),
        ("4. Confidence\nCheck", "Quality / Mismatch\n& Threshold"),
        ("5. Escalate or\nTerminate", "Early Stop vs.\nBounded Hop-Up"),
        ("6. Online Learn\n& Checkpoints", "Reward + Persist\nBandit & Alloc"),
    ]
    x_positions = [0.02, 0.185, 0.35, 0.515, 0.68, 0.845]
    for idx, ((box_title, sub), x) in enumerate(zip(boxes, x_positions)):
        rect = plt.Rectangle((x, 0.25), 0.135, 0.52, facecolor="#132238", edgecolor="#25d6ff", linewidth=1.6)
        ax.add_patch(rect)
        ax.text(x + 0.0675, 0.61, box_title, color="#74f7b6", fontsize=8, fontweight="bold", ha="center", va="center")
        ax.text(x + 0.0675, 0.38, sub, color="#e2e8f0", fontsize=7, ha="center", va="center")
        if idx < len(boxes) - 1:
            ax.annotate(
                "",
                xy=(x_positions[idx + 1] - 0.005, 0.51),
                xytext=(x + 0.138, 0.51),
                arrowprops=dict(arrowstyle="->", color="#f8c45d", lw=1.8),
            )
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    plt.tight_layout()
    plt.savefig(CHART_ARCH, facecolor=fig.get_facecolor())
    plt.close(fig)


def build_docx(bench: dict) -> None:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    title = doc.add_heading("NeuroRoute: Complete Project & Technical Working Guide", level=0)
    title.runs[0].font.color.rgb = RGBColor(12, 74, 110)

    doc.add_paragraph(
        "Evolution of GrowKaro into an AI-Powered Adaptive Inference Routing, Live Advertisement Optimization, "
        "Live Budget Allocation, and Online Multi-Armed Bandit Learning Platform."
    )

    doc.add_heading("1. Executive Overview & GrowKaro Reuse", level=1)
    doc.add_paragraph(
        "NeuroRoute evolves the inspected GrowKaro repository "
        "(https://github.com/AYUSHDHANGAR/Growkaro-AI-POWERED-Advertisemnt_optimization-Managemnet_system) "
        "and the local 10,000 x 10 binary CTR benchmark dataset (ADVERTISEMENT-CLICK_THROUGH_RATE_(BINERY).csv), "
        "preserving all original GrowKaro files untouched in d:\\GROWKARO."
    )
    reuse_items = [
        "ML Bandit Core (backend/app/ml/simulation.py): Refactored GrowKaro's BanditModel, UCBModel, ThompsonSamplingModel, EpsilonGreedyModel, SoftmaxBanditModel, and RandomBaselineModel, adding FixedRouteModel and explicit historical_replay vs synthetic_simulation tags.",
        "Dataset Ingestion & Insights (backend/app/services/dataset_service.py): Reused clean_and_validate_dataset(), dataset_statistics(), GrowKaro's rank-weighted budget formula, and insight synthesis.",
        "PDF Export & Security Foundations: Reused bcrypt + JWT authentication patterns and ReportLab PDF export, upgraded with Supabase Auth JWT verification, organization isolation, and PostgreSQL RLS.",
        "Frontend Stack & Theme: Preserved Next.js 15, React 19, Tailwind CSS, Recharts, and Lucide dark glass-panel styling while removing all hardcoded demo arrays and browser-only auth fallbacks.",
    ]
    for item in reuse_items:
        doc.add_paragraph(item, style="List Bullet")

    doc.add_heading("2. How NeuroRoute Works (Step-by-Step Lifecycle)", level=1)
    doc.add_picture(str(CHART_ARCH), width=Inches(6.4))

    steps = [
        ("Step 1 — Request Identification & Privacy-Safe Context Extraction",
         "Incoming POST /api/v1/inference calls receive a UUID request_id. Prompts are SHA-256 hashed (prompt_hash) by default rather than stored verbatim. Contextual features normalize into a 10-D vector: bias, query_length_norm, complexity_estimate, requires_retrieval, requires_tool, reasoning_difficulty, latency_urgency, budget_headroom, domain_fit, and availability_ratio."),
        ("Step 2 — Route Eligibility & Online Bandit Policy Scoring",
         "Routes marked unavailable or tripped by the 3-failure circuit breaker are excluded. The active policy (Contextual Thompson Sampling, LinUCB, Gaussian/Beta Thompson Sampling, or UCB1) scores eligible routes from persisted bandit_state matrices/posteriors combined with active allocation weights."),
        ("Step 3 — Atomic Budget Reservation & Safe Fallback",
         "Before route execution, BudgetService.reserve_budget() locks the experiment budget row (PostgreSQL SELECT FOR UPDATE / per-experiment mutex + Decimal(14,6) precision) and enforces total_budget, daily_budget, per_request_cost_limit, and per_route_caps. If depleted, NeuroRoute routes to the fallback route or executes a zero-cost safe fallback without overspending."),
        ("Step 4 — Route Execution (AI Routes A-D & Live Ad Channels)",
         "AI Inference routes span Route A (Direct Small), Route B (RAG with local TF-IDF retrieval over curated docs), Route C (Reasoning), and Route D (Reasoning + Deterministic Verification). Live Ad campaigns (domain='live_ads') route across Google Search, Meta Reels, Instagram Carousel, and Display Fallback. External OpenAI/Gemini HTTP adapters run only when NEUROROUTE_PROVIDER_MODE=live and API keys are set; otherwise deterministic_mock is tagged explicitly."),
        ("Step 5 — Multi-Objective Reward & Quality Safety Gate",
         "RewardService computes R = w_q * Quality - w_l * NormLatency - w_c * NormCost - w_f * FailurePenalty. A strict quality threshold gate prevents cheap or failed responses from earning positive rewards. Component rewards are logged individually in inference_results.reward_components."),
        ("Step 6 — Idempotent Feedback & Persistent Online Learning",
         "OnlineLearningService deduplicates feedback on (experiment_id, idempotency_key), updates only that experiment+route's bandit_state in SQLite/PostgreSQL, increments policy_version, and recovers state across restarts."),
        ("Step 7 — Separate Budget Allocation Checkpoints & Live Auto-Pilot",
         "Every N observations (default 25) or on safety/manual triggers, AllocationService invokes BudgetAllocationOptimizer independently of the learner, enforcing minimum exploration floors, maximum route concentration caps, gradual step damping, and exact 100.0000% Decimal normalization."),
    ]
    for head, body in steps:
        p = doc.add_paragraph()
        r = p.add_run(head + ": ")
        r.bold = True
        p.add_run(body)

    doc.add_heading("3. Live Advertisement & Live Budget Allotment", level=1)
    doc.add_paragraph(
        "In domain='live_ads', ad creatives and channels act as online routes with CPC/CPM cost parameters, expected CTR, "
        "and audience intent profiles. The Live Auto-Pilot runner (POST /api/v1/experiments/{id}/auto-stream/start) streams "
        "live impression contexts, reserves and settles spend atomically in budget_ledger, updates posteriors on click/conversion "
        "feedback, and dynamically shifts campaign budget shares toward higher-reward creatives at optimization checkpoints."
    )

    doc.add_heading("4. Empirical Benchmark Results (Observed Output)", level=1)
    doc.add_paragraph("A. GrowKaro 10,000 x 10 Binary CTR Historical Replay (advertisement_ctr_binary.csv):")
    doc.add_picture(str(CHART_STATIC), width=Inches(6.4))

    static_data = bench["static_growkaro_10k_replay"]
    t1 = doc.add_table(rows=1, cols=5)
    t1.style = "Table Grid"
    for idx, h in enumerate(["Algorithm", "CTR (%)", "Total Reward", "Regret", "Best Ad"]):
        t1.rows[0].cells[idx].text = h
    for algo, vals in static_data.items():
        row = t1.add_row().cells
        row[0].text = algo
        row[1].text = f"{vals['ctr_pct']:.2f}%"
        row[2].text = f"{vals['total_reward']:.1f}"
        row[3].text = f"{vals['regret']:.1f}"
        row[4].text = str(vals["best_ad"])

    doc.add_paragraph("\nB. NeuroRoute Adaptive vs. Baseline Inference Routing Benchmark (400 queries, $5.00 cap):")
    doc.add_picture(str(CHART_ROUTING), width=Inches(6.4))

    t2 = doc.add_table(rows=1, cols=6)
    t2.style = "Table Grid"
    for idx, h in enumerate(["Strategy", "Avg Quality", "Avg Latency (ms)", "Total Cost ($)", "Cum. Reward", "Cum. Regret"]):
        t2.rows[0].cells[idx].text = h
    for st in bench["synthetic_inference_routing_benchmark"]["strategies"]:
        row = t2.add_row().cells
        row[0].text = st["strategy"]
        row[1].text = f"{st['avg_quality']*100:.1f}%"
        row[2].text = f"{st['avg_latency_ms']:.1f}"
        row[3].text = f"${st['total_cost_usd']:.4f}"
        row[4].text = f"{st['cumulative_reward']:.2f}"
        row[5].text = f"{st['cumulative_regret']:.2f}"

    g_bench = bench["self_optimizing_graph_benchmark"]
    doc.add_paragraph(
        f"\nC. Self-Optimizing Computational Graph vs. Fixed Pipelines "
        f"({g_bench['rounds']} queries, ${g_bench['budget_limit_usd']:.2f} cap; "
        f"reward lift vs. best fixed: +{g_bench['reward_lift_over_best_fixed_pct']:.2f}%):"
    )
    doc.add_picture(str(CHART_GRAPH), width=Inches(6.4))

    t3 = doc.add_table(rows=1, cols=7)
    t3.style = "Table Grid"
    for idx, h in enumerate(["Pipeline", "Avg Quality", "Avg Latency (ms)", "Total Cost ($)", "Success %", "Esc. %", "Cum. Reward"]):
        t3.rows[0].cells[idx].text = h
    for p in g_bench["pipelines"]:
        row = t3.add_row().cells
        row[0].text = p["pipeline"]
        row[1].text = f"{p['avg_quality']*100:.1f}%"
        row[2].text = f"{p['avg_latency_ms']:.1f}"
        row[3].text = f"${p['total_cost_usd']:.4f}"
        row[4].text = f"{p['success_rate']*100:.1f}%"
        row[5].text = f"{p['escalation_rate_pct']:.2f}%"
        row[6].text = f"{p['cumulative_reward']:.2f}"

    doc.add_heading("5. Stack, Supabase Migrations & Verification Parity", level=1)
    doc.add_paragraph(
        "Backend: FastAPI + SQLAlchemy 2.x + Pydantic v2 + NumPy/SciPy/Pandas + ReportLab. "
        "Frontend: Next.js 15 + React 19 + Tailwind CSS + Recharts + @supabase/supabase-js. "
        "Supabase PostgreSQL migrations (001_initial_schema.sql, 002_rls_and_functions.sql, seed.sql) define 16 tables "
        "with NUMERIC(14,6) money columns, Row Level Security (is_org_member(), is_org_admin()), Supabase Realtime publication, "
        "and PL/pgSQL reserve_experiment_budget(). Local development and pytest run against SQLite WAL parity; "
        "live Supabase PostgreSQL RLS enforcement, Realtime sockets, and external OpenAI/Gemini execution require live cloud credentials."
    )

    doc.save(DOCX_OUT)


def build_pdf(bench: dict) -> None:
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("NRTitle", parent=styles["Title"], textColor=colors.HexColor("#0e7490"), fontSize=18, spaceAfter=8)
    h1 = ParagraphStyle("NRH1", parent=styles["Heading1"], textColor=colors.HexColor("#0f172a"), fontSize=12.5, spaceBefore=10, spaceAfter=5)
    body = ParagraphStyle("NRBody", parent=styles["BodyText"], fontSize=9.2, leading=13, spaceAfter=5)

    doc = SimpleDocTemplate(str(PDF_OUT), pagesize=letter, leftMargin=42, rightMargin=42, topMargin=34, bottomMargin=34)
    story = [
        Paragraph("NeuroRoute: Complete Project & Technical Working Guide", title_style),
        Paragraph(
            "Evolution of GrowKaro into an Adaptive AI Inference Routing, Live Advertisement Optimization, "
            "Atomic Budget Control & Online Multi-Armed Bandit Learning Platform.",
            body,
        ),
        Spacer(1, 4),
        Paragraph("1. Project Architecture & GrowKaro Evolution", h1),
        Paragraph(
            "NeuroRoute preserves all original GrowKaro files intact while refactoring its UCB1, Thompson Sampling, "
            "Epsilon-Greedy, Softmax, dataset validation, ReportLab PDF export, and Next.js 15 + FastAPI stack into a "
            "multi-tenant, organization-isolated platform supporting static replay and live online learning.",
            body,
        ),
        RLImage(str(CHART_ARCH), width=510, height=150),
        Spacer(1, 6),
        Paragraph("2. How NeuroRoute Works (End-to-End Pipeline)", h1),
        Paragraph(
            "<b>1. Context & Privacy:</b> Incoming requests receive a UUID, SHA-256 prompt hash, and 10-D normalized context vector "
            "(length, complexity, RAG/tool flags, reasoning difficulty, latency SLA, budget ratio, domain, availability).<br/>"
            "<b>2. Online Bandit Scoring:</b> Contextual Thompson Sampling, LinUCB, Gaussian/Beta Thompson Sampling, or UCB1 scores eligible "
            "routes using persisted bandit_state matrices/posteriors.<br/>"
            "<b>3. Atomic Budget Reservation:</b> BudgetService locks the experiment budget, validates total/daily/per-request/per-route limits "
            "using Decimal arithmetic, writes a 'reserve' ledger entry, or activates a safe zero-overspend fallback route.<br/>"
            "<b>4. Route Execution:</b> Executes Route A (Direct Small), Route B (Local TF-IDF RAG), Route C (Reasoning), Route D (Reasoning + Verifier), "
            "or Live Ad Creatives (domain='live_ads') via explicit deterministic_mock or configured live OpenAI/Gemini adapters.<br/>"
            "<b>5. Multi-Objective Reward & Safety Gate:</b> Computes R = w_q*Quality - w_l*NormLatency - w_c*NormCost - w_f*FailurePenalty, blocking "
            "positive rewards when quality fails the configured threshold.<br/>"
            "<b>6. Idempotent Online Learning & Checkpoints:</b> Feedback deduplicates on (experiment_id, idempotency_key), updates persisted "
            "bandit_state, and every N observations triggers BudgetAllocationOptimizer (min exploration floor, max route cap, step damping).",
            body,
        ),
        Paragraph("3. Live Advertisement & Automatic Budget Allotment", h1),
        Paragraph(
            "In domain='live_ads', ad creatives and channels (Google Search, Meta Reels, Instagram Carousel, Display Fallback) act as live routes. "
            "Auto-Pilot streams impression contexts, reserves/settles CPC spend atomically in budget_ledger, updates posteriors from click/conversion "
            "feedback, and re-allocates budget shares automatically at optimization checkpoints.",
            body,
        ),
        PageBreak(),
        Paragraph("4. Observed Static & Synthetic Benchmark Results", h1),
        Paragraph("A. GrowKaro 10,000 x 10 Binary CTR Historical Replay (advertisement_ctr_binary.csv):", body),
        RLImage(str(CHART_STATIC), width=510, height=162),
        Spacer(1, 4),
    ]

    static_rows = [["Algorithm", "CTR (%)", "Total Reward", "Regret", "Best Ad"]]
    for algo, vals in bench["static_growkaro_10k_replay"].items():
        static_rows.append([algo, f"{vals['ctr_pct']:.2f}%", f"{vals['total_reward']:.1f}", f"{vals['regret']:.1f}", str(vals["best_ad"])])
    t_static = Table(static_rows, colWidths=[125, 80, 95, 95, 95], rowHeights=15)
    t_static.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.extend([
        t_static,
        Spacer(1, 6),
        Paragraph("B. NeuroRoute Adaptive vs. Baseline Inference Routing Benchmark (400 queries, $5.00 budget):", body),
        RLImage(str(CHART_ROUTING), width=510, height=166),
        Spacer(1, 4),
    ])

    route_rows = [["Strategy", "Avg Quality", "Avg Latency", "Total Cost", "Cum. Reward", "Cum. Regret"]]
    for st in bench["synthetic_inference_routing_benchmark"]["strategies"]:
        route_rows.append([
            st["strategy"],
            f"{st['avg_quality']*100:.1f}%",
            f"{st['avg_latency_ms']:.1f} ms",
            f"${st['total_cost_usd']:.4f}",
            f"{st['cumulative_reward']:.2f}",
            f"{st['cumulative_regret']:.2f}",
        ])
    t_route = Table(route_rows, colWidths=[140, 70, 75, 75, 75, 75], rowHeights=15)
    t_route.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0e7490")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 7.8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    stack_rows = [
        ["Layer", "Implemented Stack", "Key Files"],
        ["Backend API", "FastAPI + Pydantic v2 + SQLAlchemy 2.x", "backend/app/main.py, api/v1/*.py, services/*.py"],
        ["Graph & ML Core", "ComplexityEstimator, GraphPlanner,\nLinUCB, CTS, TS, UCB1", "backend/app/ml/graph_planner.py,\ntools.py, simulation.py"],
        ["Frontend UI", "Next.js 15 + React 19 + Tailwind + Recharts", "frontend/src/app/*, frontend/src/lib/api.js"],
        ["Supabase DB & RLS", "16 tables, NUMERIC(14,6), RLS, PL/pgSQL RPC", "supabase/migrations/001*.sql, 002*.sql, seed.sql"],
    ]
    t_stack = Table(stack_rows, colWidths=[90, 205, 215])
    t_stack.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 7.8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    g_bench = bench["self_optimizing_graph_benchmark"]
    graph_rows = [["Pipeline", "Quality", "Latency", "Cost", "Success", "Esc. %", "Cum. Reward"]]
    for p in g_bench["pipelines"]:
        graph_rows.append([
            p["pipeline"],
            f"{p['avg_quality']*100:.1f}%",
            f"{p['avg_latency_ms']:.1f} ms",
            f"${p['total_cost_usd']:.4f}",
            f"{p['success_rate']*100:.1f}%",
            f"{p['escalation_rate_pct']:.2f}%",
            f"{p['cumulative_reward']:.2f}",
        ])
    t_graph = Table(graph_rows, colWidths=[145, 55, 65, 60, 55, 55, 75], rowHeights=15)
    t_graph.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#065f46")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 7.8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    story.extend([
        t_route,
        PageBreak(),
        Paragraph("4C. Self-Optimizing Computational Graph vs. Fixed Pipelines", h1),
        Paragraph(
            f"Dynamic routing across ComplexityEstimator, Vision/Audio, TF-IDF RAG, Safe AST External Tools, Tiered Models "
            f"(Small / Medium / Reasoning), VerifierModel, ConfidenceCheck, and bounded Escalation achieved "
            f"+{g_bench['reward_lift_over_best_fixed_pct']:.2f}% cumulative reward over the strongest fixed pipeline "
            f"({g_bench['rounds']} queries, ${g_bench['budget_limit_usd']:.2f} cap).",
            body,
        ),
        RLImage(str(CHART_GRAPH), width=510, height=166),
        Spacer(1, 5),
        t_graph,
        PageBreak(),
        Paragraph("5. Tech Stack, Supabase Schema & Security Architecture", h1),
        t_stack,
        Spacer(1, 8),
        Paragraph(
            "<b>Database Parity & Isolation:</b> Supabase migrations (001_initial_schema.sql, 002_rls_and_functions.sql, seed.sql) "
            "provision 16 tables with NUMERIC(14,6) money columns, Row Level Security (is_org_member(), is_org_admin()), Supabase Realtime "
            "publications, and PL/pgSQL reserve_experiment_budget(). SQLAlchemy ORM (orm.py) mirrors these constraints using portable "
            "Uuid(as_uuid=False), check constraints, and partial unique idempotency indexes for SQLite WAL local dev.",
            body,
        ),
        Paragraph(
            "<b>Security & Reliability Controls:</b> Server-derived organization scoping (never trusts client org/user IDs), dual JWT "
            "verification (local HS256 + optional Supabase Auth JWT), SHA-256 hash-only prompt privacy, 3-failure circuit breaker, bounded "
            "rate limiting, and zero floating-point monetary arithmetic.",
            body,
        ),
        Paragraph("6. Environment Parity & Verification Scope", h1),
        Paragraph(
            "<b>Local Verification Passed:</b> Backend pytest suite (14 tests covering ML algorithms, dynamic computational graph tiers, "
            "safe AST tool math, confidence escalation, 12-thread concurrent budget reservations, org isolation, restart persistence, "
            "GrowKaro 10k replay, PDF export), live Ads checkpoint flow, reproducible benchmarks, and Next.js 15 production build.<br/>"
            "<b>External Cloud Dependencies:</b> Running live Supabase RLS policies under auth.uid() and Realtime websockets requires a live "
            "Supabase Postgres project (DATABASE_URL, SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY, SUPABASE_JWT_SECRET). "
            "External LLM execution requires NEUROROUTE_PROVIDER_MODE=live with OPENAI_API_KEY or GEMINI_API_KEY.",
            body,
        ),
    ])
    doc.build(story)


def main() -> None:
    bench = json.loads(BENCH_JSON.read_text(encoding="utf-8"))
    generate_charts(bench)
    build_docx(bench)
    build_pdf(bench)
    shutil.copy2(DOCX_OUT, PARENT_DIR / DOCX_OUT.name)
    shutil.copy2(PDF_OUT, PARENT_DIR / PDF_OUT.name)
    print("Generated:", DOCX_OUT, PDF_OUT)


if __name__ == "__main__":
    main()
