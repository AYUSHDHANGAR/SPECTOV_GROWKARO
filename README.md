<div align="center">

<h1>NeuroRoute (SNH-AI-02) × GROWKARO</h1>
<p><b>Self-Optimizing AI Computational Graph, Contextual Reinforcement Learning Router, Atomic Budget Controller &amp; Live Advertisement Optimization Platform</b></p>
<p><i>One adaptive decision &amp; budget kernel: dynamically planning per-query LLM inference graphs (<code>Complexity → RAG / Vision / AST Tools → Confidence Escalation</code>) and proving the same Bandit RL + Atomic Ledger engine on live ad selection, spend rebalancing, and automated PDF/DOCX/TSV reporting.</i></p>

<p>
  <a href="https://spectov-growkaro.vercel.app"><b>🌐 Live App (Vercel)</b></a> ·
  <a href="https://youtu.be/ifkpT6BM7SE?si=fpcVVv2yUo0J3Rxv"><b>🎥 Demo Video (YouTube)</b></a> ·
  <a href="docs/GROWKARO_NeuroRoute_Pitch_Deck.pptx"><b>📊 10-Slide Pitch PPT</b></a> ·
  <a href="#-snh-ai-02-judge-verification-matrix"><b>🎯 SNH-AI-02 Proof Matrix</b></a> ·
  <a href="#-ad-selection-budget-allocation--automated-reports-growkaro"><b>📢 Live Ad &amp; Budget Suite</b></a> ·
  <a href="#-verified--reproducible-benchmarks"><b>📈 Benchmarks</b></a>
</p>

[![Pytest](https://img.shields.io/badge/Backend%20Tests-17%20Passed-10b981?style=for-the-badge)](backend/tests)
[![Next.js](https://img.shields.io/badge/Next.js%2015-14%20App%20Routes-25d6ff?style=for-the-badge)](frontend/src/app)
[![FastAPI](https://img.shields.io/badge/FastAPI-47%20API%20Endpoints-8b5cf6?style=for-the-badge)](backend/app/api/v1)
[![Supabase](https://img.shields.io/badge/Supabase-18%20RLS%20Tables%20%7C%207%20Realtime-74f7b6?style=for-the-badge)](supabase/migrations)
[![Graph Lift](https://img.shields.io/badge/AI%20Graph-94.33%25%20Early%20Stop%20%7C%20%2B5.27%25%20Reward-06b6d4?style=for-the-badge)](#-verified--reproducible-benchmarks)
[![Ad Lift](https://img.shields.io/badge/Ad%20RL-61.64%25%20CSV%20%7C%20%2B109.2%25%20UI%20Lift-f59e0b?style=for-the-badge)](#-verified--reproducible-benchmarks)

</div>

<br>

![GROWKARO x NeuroRoute End-to-End Architecture](docs/architecture_live_ad_routing.png)

> **Creator & Author:** **Ayush Dhangar** (`SPECTOV_GROWKARO`)  
> **🌐 Live Deployment:** [`https://spectov-growkaro.vercel.app`](https://spectov-growkaro.vercel.app) &nbsp;|&nbsp; **🎥 Demo Video:** [`YouTube Walkthrough`](https://youtu.be/ifkpT6BM7SE?si=fpcVVv2yUo0J3Rxv) &nbsp;|&nbsp; **📊 Pitch Deck:** [`GROWKARO_NeuroRoute_Pitch_Deck.pptx`](docs/GROWKARO_NeuroRoute_Pitch_Deck.pptx)

---

## ⚡ 60-Second Judge Quickstart

Open [`https://spectov-growkaro.vercel.app`](https://spectov-growkaro.vercel.app), click **Live AI Graph Router** (or **Live Ad Showcase**), and press **`1-Click Launch Judge Demo`** on the workspace gate to enter immediately:

1. **Verify `SNH-AI-02` Adaptive AI Inference (`/live-routing`):** Click the 4 built-in presets in order — **Easy (`~120 ms`)** → **Moderate RAG + Tool (`~600 ms`)** → **High-Risk Vision + Verifier (`~2.5 s`)** → **Auto-Escalation Demo** (`confidence_threshold = 0.96`). Watch the execution trace build a custom DAG per query, invoke RAG/AST tools dynamically, check confidence, and escalate atomically (`esc1` → `esc2`) inside budget caps.
2. **Verify Live Ad RL, Budget Allocation & Reports (`/live-ad-feed` & `/budget-management`):** Click **`Load 6 Ready-Made Ad Banners`** (or upload 5–10 images) → **`Simulate 25 Visitors`** → **`Auto-Promote Top 3 (85% Budget)`** → inspect the double-entry **`BudgetLedger`** and export **`.pdf` / `.docx` / `.tsv`** campaign reports.
3. **Verify Benchmarks & CSV Replay (`/results` & `/optimization`):** Click **`Replay 10,000 × 10 Dataset`** or run the **6-Strategy Routing** and **Self-Optimizing Graph vs. Fixed Pipeline** benchmarks live.

---

## 🎯 `SNH-AI-02` Judge Verification Matrix

Modern AI pipelines waste latency and compute by forcing every input through a static `Input → Large Model → Output` chain. **NeuroRoute** solves **`SNH-AI-02`** by combining **Contextual Reinforcement Learning (`LinUCB` & `Contextual Thompson Sampling`)**, **Rule/Heuristic Complexity Estimation**, **Tool-Augmented Graph Execution**, and **Atomic Budget Locking**:

```text
Input Prompt + Context
  │
  ▼
1. ComplexityEstimator ──▶ Assesses difficulty, risk tier, vision, RAG & tool needs + budget slice
  │
  ▼
2. ComputationalGraphPlanner + Contextual RL (LinUCB / Contextual TS, 10-D context vector)
  │   └── Dynamically wires only needed nodes:
  │       [VisualProcessor] ─▶ [TF-IDF RAG] ─▶ [Safe AST/ROI Tool] ─▶ [Route A/B/C Model] ─▶ [Verifier]
  ▼
3. Atomic Reserve (`init`) ──▶ Executes Graph Nodes & Multi-Objective Quality Gate Reward
  │
  ▼
4. ConfidenceCheck (`estimate_execution_confidence`)
  ├── confidence >= threshold ──▶ Early Termination (94.33% of benchmark queries)
  └── confidence < threshold  ──▶ Atomic Hop Reserve (`esc1` → `esc2`) & Escalate (`small → medium → reasoning → verifier`)
```

### Requirement-to-Code Proof Table

| `SNH-AI-02` Challenge Question | Exact Implementation in This Repository | Verified Source |
| :--- | :--- | :--- |
| **Which model should run?** | **2 collaborating AI layers:** 10-D Contextual Bandits (`LinUCBPolicy`, `ContextualThompsonSamplingPolicy`) score Routes `A–D` online from rewards; `ComputationalGraphPlanner.build_plan()` pairs complexity tier & latency SLA to choose `small`, `medium` (`rag`), `reasoning`, or `verified`. | [`contextual_bandit.py`](backend/app/ml/contextual_bandit.py) · [`graph_planner.py`](backend/app/ml/graph_planner.py) |
| **Whether retrieval (RAG) is necessary?** | `ComplexityEstimator` checks `requires_retrieval` and RAG cues, selectively executing TF-IDF cosine retrieval (`retrieve_rag_context`) only when grounding is needed (`0 ms` when skipped). | [`graph_planner.py`](backend/app/ml/graph_planner.py#L117-L123) · [`inference_service.py`](backend/app/services/inference_service.py#L55-L72) |
| **Whether multimodal processing is required?** | `ComplexityEstimator` detects `vision` / `image` modalities and visual keywords to attach the `VisualProcessor` node. *(Note: active multimodal routing covers **vision**; audio detection is intentionally omitted from the active planner.)* | [`graph_planner.py`](backend/app/ml/graph_planner.py#L102-L106) |
| **Whether an external tool should be invoked?** | Detects arithmetic expressions, `spend=`/`revenue=` ROI specs, or JSON blocks and invokes `run_deterministic_external_tool()` — featuring a safe AST math evaluator (zero `eval()`), ROI calculator, and structured validator. | [`tools.py`](backend/app/ml/tools.py#L41-L100) |
| **Whether another model should verify the result?** | High-risk domains (`finance`, `medical`, `legal`, `security`, `compliance`, `math`) or `complexity >= 0.70` automatically attach `VerifierModel` (`route-d-verified`), plus optional `reference_answer` token-overlap scoring (`reference_benchmark`). | [`graph_planner.py`](backend/app/ml/graph_planner.py#L265-L277) · [`inference_service.py`](backend/app/services/inference_service.py#L282-L287) |
| **How much computational budget should be allocated?** | Enforces tier budget caps (`$0.005` easy, `$0.025` moderate, `$0.08` high-risk) and executes atomic `reserve_budget()` → `settle_budget()` (`Decimal` `NUMERIC(14, 6)`, idempotency keys `init`/`esc1`/`esc2`, per-route caps, and zero-cost fallback). | [`budget_service.py`](backend/app/services/budget_service.py#L64-L231) |
| **When should the system stop reasoning / escalate?** | `estimate_execution_confidence()` calibrates confidence (`0.05–0.99`) across model-complexity alignment, RAG grounding, tool success, and verifier pass. Stops early when confident; else escalates (`small → medium → reasoning → verifier`) up to `max_escalations`. | [`graph_executor_service.py`](backend/app/services/graph_executor_service.py#L303-L410) |
| **Measurable improvement over fixed pipelines?** | Reproducible benchmark (`300` mixed queries, `$3.00` cap): NeuroRoute Graph achieves **`0.9034` avg quality**, **`100%` completion**, **`94.33%` early stop**, and **`+5.27%` reward lift** over the best fixed pipeline (`fixed_medium_rag`), while `fixed_large_verified` exhausts budget at `51%`. | [`simulation.py`](backend/app/ml/simulation.py) · [`latest_benchmark_results.json`](experiments/benchmarks/latest_benchmark_results.json) |

---

## 🔄 How AI Routing, Ad Optimization, Budget Allocation & Reporting Work Together

Instead of building two disconnected apps, **GROWKARO × NeuroRoute** uses **one shared RL + Atomic Budget Kernel** across two high-waste domains:

1. **Workload 1 — Self-Optimizing AI Inference Graph (`/live-routing`):** Saves LLM compute and enforces quality gates using the 6-stage graph + Contextual Bandits + multi-objective reward (`R = w_q·Quality − w_l·Latency − w_c·Cost − w_f·Failure` with negative reward clamping on quality-gate failures in [`reward_model.py`](backend/app/ml/reward_model.py)).
2. **Workload 2 — Live Ad Selection, Budget Optimization & Reports (`/live-ad-feed`, `/results`, `/optimization`, `/budget-management`):** Treats ad creatives and promotion channels as bandit arms to eliminate wasted ad spend, runs autonomous CTR optimization sweeps ([`auto_stream_service.py`](backend/app/services/auto_stream_service.py)), allocates spend atomically, and exports stakeholder reports.

### Live Execution Sequence (Every Ad Impression or AI Query)

```mermaid
sequenceDiagram
    participant V as Visitor / Query Caller
    participant R as RL Orchestrator & Graph Planner
    participant B as Atomic BudgetLedger (Decimal)
    participant O as BudgetOptimizer + Recharts UI

    V->>R: Serve Ad Impression or AI Prompt
    alt Live Ads Phase 1: Fair A/B Warmup (obs < warmup_ab_rounds)
        R->>R: Round-robin rotation (obs % N) -> Unbiased cold-start data
    else Live Ads Phase 2 RL / AI Graph Routing
        R->>R: Score via Thompson / UCB1 / LinUCB / Contextual TS (+ Graph Plan for AI)
    end
    R->>B: reserve_budget() (Checks total, daily & per-route caps -> fallback if tight)
    B-->>V: Serve Winning Ad Banner (or Execute Graph + Confidence Check / Escalate)
    V->>R: Visitor Click (+1) / Skip (0) or Auto-Quality Feedback -> settle_budget()
    R->>O: Update Bandit Posterior & Bump Policy vN -> Autonomous CTR Sweep
    O-->>V: Rebalance [5% Floor..75% Cap] / Top-3 85% + Refresh Charts & Exports
```

---

## 📢 Ad Selection, Budget Allocation & Automated Reports (`GrowKaro`)

### 1. Pre-Campaign Creation & Channel Strategy (`/ad-creation`, `/promoter-guide`)
* **Ad Creation Studio ([`/ad-creation`](frontend/src/app/ad-creation/page.jsx)):** Structured campaign brief builder turning Business Category (*Loan & Finance, Food, Local Service, Fashion & Beauty, Education, Travel*), Channel (*Facebook, Instagram, Google Search, Google Display, Food blog/native, TikTok*), and Objective (*Leads, Sales, Traffic, Awareness*) into headlines, primary copy, CTAs, creative guides, and 2-hook A/B test plans.
* **8-Channel Promoter Guide ([`/promoter-guide`](frontend/src/app/promoter-guide/page.jsx)):** Compares **8 promotion platforms** (*Google Search, Facebook Traffic, Facebook Leads, Instagram, Google Display, Food blogs & native, TikTok, LinkedIn*) using CTR benchmarks (`0.27%`–`6.66%`), CPC/CPM/CPL cost signals, and sector playbooks ([`ad-platforms.js`](frontend/src/lib/ad-platforms.js)).

### 2. Offline Replay & Live Website Ad Optimization (`/results`, `/optimization`, `/live-ad-feed`)
* **Historical CSV/XLSX Replay & GrowScore (`/results`, `/optimization`):** Validates `{0, 1}` click sheets via [`clean_and_validate_dataset`](backend/app/services/dataset_service.py#L55-L84), computes **GrowScore (`300–900`)** with plain-language recommendations, runs 5-way RL replays, and provides a live interactive **RL Convergence Simulator**.
* **Live Website Ad Display (`/live-ad-feed`):** Upload **5–10 banner creatives** (or load **6 built-in sample creatives**), cycle Phase 1 fair A/B warmup → Phase 2 live RL (`Thompson Sampling`, `UCB1`, `Contextual TS`, `LinUCB`, `ε-Greedy`, `Softmax`) across 4 visitor segments, test clicks/skips or run **`Simulate 25/100 Visitors`** / **`Auto-Stream`**, spotlight the **#1 Winner**, and trigger **`Auto-Promote Top 3 (85% Budget)`** (`[40%, 27%, 18%]` + `15%` exploration reserve).

### 3. Dual Guardrailed Budget Engine (`/budget-management`)
* **Static Rank-Weighted Budget Planner (`₹` INR / `$` USD):** Splits any campaign total across 6 allocation formulas (`rank_weighted`, `thompson_sampling`, `ucb`, `epsilon_greedy`, `softmax`, `traditional_ab`) in [`compute_rank_budget_allocation`](backend/app/services/dataset_service.py#L121-L181).
* **Live Atomic Budget Controller:** [`BudgetAllocationOptimizer`](backend/app/ml/budget_optimizer.py#L34-L219) enforces `[5% min floor .. 75% max cap]` via water-filling simplex projection, `20%` step damping to prevent whipsaw shifts, exact `Decimal("100.0000")` sum normalization, manual splits, **version rollback**, and an immutable double-entry **`BudgetLedger`**.

### 4. Automated Report Creation (`.pdf`, `.docx`, `.tsv`)
* **Backend Audit Exports ([`experiments.py`](backend/app/api/v1/experiments.py#L480-L678)):** 1-click export of live campaign & AI routing performance into **PDF (`ReportLab`)**, **Word (`.docx` via `python-docx`)** with Top-3 promotion tables and sweep history, and **`.tsv`** full impression-by-impression audit logs.
* **Printable GrowScore Reports ([`report.js`](frontend/src/lib/report.js)):** Client-side printable stakeholder summary for uploaded/manual datasets.

### Case Study: Coca-Cola 10-Ad Optimization Journey
Suppose **Coca-Cola** runs **10 creatives (`Ad 1`–`Ad 10`)** *(illustrative walkthrough applying the balanced 10k benchmark & live showcase workflow)*: equal A/B wastes `70%` of traffic on weak creatives (`12.51%` baseline CTR), whereas Phase 1 fair warmup → Phase 2 Thompson Sampling + Top-3 85% promotion concentrates spend on winning creatives (`26.17%` balanced suite CTR, `78` regret).

![Coca-Cola 10-Ad Optimization Case Study](docs/chart_cocacola_case_study.png)

---

## 📸 Live App Screenshots

| Self-Optimizing Graph & Auto-Escalation (`/live-routing`) | Live Ad Creative Optimizer (`/live-ad-feed`) |
| :---: | :---: |
| ![Live Routing Auto-Escalation](docs/screenshots/SS1_LiveRouting_AutoEscalation.png) | ![Live Ad Feed CTR Rebalance](docs/screenshots/SS2_LiveAdFeed_CTR_Rebalance.png) |

| Top-1 Spotlight & Top-3 85% Promotion (`/live-ad-feed`) | Multi-Model RL vs. A/B Benchmark (`/optimization`) |
| :---: | :---: |
| ![Top-1 Winner and Top-3 Promotion Board](docs/screenshots/SS4_Top1_Winner_And_Top3_Promotion.png) | ![Optimization RL vs AB Comparison](docs/screenshots/SS3_Optimization_RL_Benchmark.png) |

---

## 📈 Verified & Reproducible Benchmarks

Reproduce Suites 1–3 directly via [`run_benchmarks.py`](experiments/benchmarks/run_benchmarks.py) (`python experiments/benchmarks/run_benchmarks.py`), outputting [`latest_benchmark_results.json`](experiments/benchmarks/latest_benchmark_results.json).

### 1. `SNH-AI-02` Self-Optimizing Computational Graph vs. Fixed Pipelines (`300` Mixed Queries, `$3.00` Cap)
Source: [`run_self_optimizing_graph_benchmark`](backend/app/ml/simulation.py)

| Pipeline | Avg Quality | Avg Speed | Total Cost | Queries Completed | Budget Used | Reward Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `fixed_small_only` | `0.5802` | `120.0 ms` | `$0.3600` | `49.67%` | `12.0%` | `2.76` |
| `fixed_medium_rag` | `0.8359` | `600.0 ms` | `$1.4100` | `100.0%` | `47.0%` | `138.08` |
| `fixed_large_verified` | `0.4805` | `1282.35 ms` | `$2.9835` | `51.0%` | `99.45%` *(exhausted)* | `-61.15` |
| **`neuroroute_self_optimizing_graph`** | **`0.9034`** | `811.83 ms` | `$2.0318` | **`100.0%`** | `67.73%` | **`145.36 (+5.27% Lift)`** |

> Fixed large+verified models burn the `$3.00` cap at `51%` completion. **NeuroRoute** completes **`100%`** of queries at **`0.9034` quality**, early-terminating **`94.33%`** and escalating only **`5.67%`**.

### 2. 6-Strategy AI Inference Routing Benchmark (`400` Queries, `$5.00` Cap)
Source: [`run_synthetic_routing_benchmark`](backend/app/ml/simulation.py)

| Strategy | Avg Quality | Avg Latency | Total Cost | Success Rate | Cumulative Reward | Regret |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `rule_based` | `0.8724` | `1073.59 ms` | `$3.0678` | `100.0%` | `181.01` | `3.28` |
| **`linucb` (Contextual RL)** | **`0.8675`** | `1295.92 ms` | `$3.8061` | **`99.75%`** | **`172.33`** | `11.89` |
| `fixed_rag` | `0.7690` | `762.06 ms` | `$1.8000` | `100.0%` | `165.92` | `18.20` |
| `contextual_thompson_sampling` | `0.8552` | `1438.61 ms` | `$4.3395` | `99.75%` | `164.99` | `19.24` |
| `always_large` | `0.8554` | `1654.47 ms` | `$4.8000` | `100.0%` | `161.27` | `23.02` |
| `random_routing` | `0.7751` | `1235.61 ms` | `$3.7086` | `92.5%` | `130.92` | `53.20` |
| `always_small` | `0.5411` | `280.76 ms` | `$0.4800` | `74.0%` | `44.98` | `139.05` |

### 3. Backend Historical Ad Replay (`advertisement_ctr_binary.csv`, `10,000 × 10` Raw Matrix)
Source: [`latest_benchmark_results.json`](experiments/benchmarks/latest_benchmark_results.json) & [`advertisement_ctr_binary.csv`](experiments/datasets/advertisement_ctr_binary.csv) *(raw matrix includes dominant `Ad 10` at `61.99%` CTR)*

| Policy | Execution Mode | Empirical CTR | Total Clicks | Pseudo-Regret | Best Arm | Convergence Round |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Thompson Sampling** | `historical_replay` | **`61.64%`** | **`6,164`** | **`35`** | `Ad 10` | Round `250` |
| **UCB1** | `historical_replay` | `61.24%` | `6,124` | `75` | `Ad 10` | Round `276` |
| **Softmax** | `historical_replay` | `59.09%` | `5,909` | `290` | `Ad 10` | Round `250` |
| **Epsilon-Greedy** | `historical_replay` | `57.39%` | `5,739` | `460` | `Ad 10` | Round `250` |
| **Random Baseline** | `historical_replay` | `18.17%` | `1,817` | `4,382` | `Ad 5` | — |
| **Fixed Route** | `historical_replay` | `17.03%` | `1,703` | `4,496` | `Ad 1` | Round `250` |

### 4. Preloaded UI Balanced CTR Suite (`10,000 × 10` Default Comparison View)
Source: [`bandit-algorithms.js`](frontend/src/lib/bandit-algorithms.js) *(default UI baseline before uploading a custom CSV or running `Replay 10,000 × 10 Dataset` on `/results`, illustrating balanced multi-ad CTR where `Ad 5` is the `26.95%` winner vs `12.51%` equal split)*

| Algorithm | Measured CTR | Total Clicks | Regret | Convergence & Lift vs. A/B |
| :--- | :---: | :---: | :---: | :--- |
| **Thompson Sampling** | **`26.17%`** | **`2,617`** | **`78`** | Round `184` (**`+109.2%`** extra clicks) |
| **UCB1** | `21.78%` | `2,178` | `517` | Round `342` (`+74.1%`) |
| **Epsilon-Greedy (`ε=0.1`)** | `20.37%` | `2,037` | `658` | Round `510` (`+62.8%`) |
| **Softmax** | `16.66%` | `1,666` | `1,029` | Round `780` (`+33.2%`) |
| **Traditional A/B** | `12.51%` | `1,251` | `1,444` | Never adapts *(Baseline)* |

---

## 🧩 Complete Platform Modules (`14` Next.js App Routes)

| Route | Module | What It Does |
| :--- | :--- | :--- |
| [`/live-routing`](frontend/src/app/live-routing/page.jsx) | **Live AI Computational Graph** | `SNH-AI-02` console: presets, complexity/risk/SLA controls, DAG hop trace, confidence gate, escalation (`esc1`→`esc2`), route circuit toggling, user feedback. |
| [`/live-ad-feed`](frontend/src/app/live-ad-feed/page.jsx) | **Live Website Ad Optimizer** | Upload 5–10 images or load 6 sample creatives, Phase 1 A/B → Phase 2 RL, click/skip or burst simulation, Top-1 spotlight, Top-3 `85%` promotion, `.pdf`/`.docx`/`.tsv` exports. |
| [`/budget-management`](frontend/src/app/budget-management/page.jsx) | **Budget & Atomic Ledger** | Dual static `₹`/`$` 6-mode planner + live atomic caps (`[5%..75%]`, `20%` damping), manual overrides, version rollback, double-entry `BudgetLedger`. |
| [`/results`](frontend/src/app/results/page.jsx) | **Dataset Lab & GrowScore** | CSV/XLSX `{0, 1}` upload & validation, manual row editor, 1-click `10,000 × 10` backend replay, **GrowScore (`300–900`)**, org history, printable PDF. |
| [`/optimization`](frontend/src/app/optimization/page.jsx) & `/experiments` | **RL & Graph Benchmark Lab** | 5-model RL vs. A/B comparison, animated RL convergence simulator, 6-strategy routing benchmark, self-optimizing graph benchmark. |
| [`/dashboard`](frontend/src/app/dashboard/page.jsx) & [`/analytics`](frontend/src/app/analytics/page.jsx) | **Command & Posterior Analytics** | Auto-pilot stream controls, CTR sweep triggers, persisted `BanditState` posteriors, `OptimizationRun` rationales, Supabase Realtime / SSE sync. |
| [`/ad-creation`](frontend/src/app/ad-creation/page.jsx) & [`/promoter-guide`](frontend/src/app/promoter-guide/page.jsx) | **Ad Studio & Channel Guide** | Structured copy/hook brief builder + 8-channel CTR/CPC comparison & sector playbooks. |
| [`/admin`](frontend/src/app/admin/page.jsx), `/login`, `/signup`, `/` | **Multi-Tenant Auth & Governance** | Dual JWT auth, 1-click Judge Demo sandbox login, org isolation, lifecycle controls, immutable `audit_logs`. |

---

## 🏗️ Architecture, Supabase Database & Honest Scope

![Full-Stack System & Cloud Deployment Architecture](docs/architecture_system_stack.png)

### Tech Stack & Verified Engineering Scope
* **Frontend (`14` App Routes, `18` Next.js build targets):** Next.js 15, React 19, Tailwind CSS, Recharts, GSAP, Framer Motion, Lucide Icons
* **Backend (`47` HTTP Endpoints · `9` ML Modules · `12` Services):** Python, FastAPI, SQLAlchemy (`Decimal` `NUMERIC(14, 6)`), NumPy, SciPy, Pandas, OpenPyXL, ReportLab (PDF), python-docx (Word), Matplotlib
* **Database, Auth & Realtime:** Supabase PostgreSQL (**18 RLS-isolated tables**, **7 Realtime publications**, atomic row-locking PL/pgSQL functions) + SQLite WAL local dev parity
* **Security & Automated Tests (`17/17` Passed):** Dual JWT auth (Supabase Auth + HS256/`bcrypt`), server-side org scoping, SHA-256 prompt hashing (`hash_only`), sliding-window rate limiter, `3`-failure `30s` route circuit breakers, verified across [`test_api_e2e.py`](backend/tests/test_api_e2e.py), [`test_budget_concurrency.py`](backend/tests/test_budget_concurrency.py), [`test_graph_architecture.py`](backend/tests/test_graph_architecture.py), and [`test_ml_algorithms.py`](backend/tests/test_ml_algorithms.py).

### Supabase Schema (`18` Org-Isolated Tables)

```mermaid
erDiagram
    organizations ||--o{ organization_members : "contains"
    users_profiles ||--o{ organization_members : "joins"
    organizations ||--o{ datasets : "owns"
    datasets ||--o{ static_experiment_runs : "replays"
    organizations ||--o{ experiments : "scopes"
    experiments ||--o{ inference_routes : "configures"
    experiments ||--o{ inference_requests : "serves"
    inference_requests ||--o{ inference_results : "logs output"
    inference_requests ||--o{ graph_execution_traces : "traces hops"
    inference_requests ||--o{ feedback_events : "records clicks"
    experiments ||--|| budgets : "enforces caps"
    budgets ||--o{ budget_ledger : "tracks spend"
    experiments ||--o{ route_allocations : "stores shares"
    experiments ||--o{ bandit_state : "saves RL state"
    experiments ||--o{ optimization_runs : "logs rebalances"
    experiments ||--o{ live_ctr_automation_events : "audits sweeps"
    organizations ||--o{ audit_logs : "records admin logs"
```

### Verified Core vs. Configurable Demo Modes (Full Transparency)

| Capability | Production / Deterministic Core | Demo / Serverless Mode Behavior |
| :--- | :--- | :--- |
| **LLM Execution (`/live-routing`)** | Set `NEUROROUTE_PROVIDER_MODE=live` with `OPENAI_API_KEY` or `GEMINI_API_KEY` for live model calls + TF-IDF RAG + AST/ROI tools. | Defaults to `NEUROROUTE_PROVIDER_MODE=mock` (`deterministic_mock`) for reproducible, zero-cost evaluation without API keys. |
| **Vercel Live Hosting** | Configure `BACKEND_API_URL` on Vercel to proxy `/api/v1/*` to FastAPI + Supabase PostgreSQL. | When `BACKEND_API_URL` is unset, [`standalone-backend.js`](frontend/src/lib/standalone-backend.js) executes the RL, graph, budget ledger, and export runtime directly in browser `localStorage` so the live URL works out-of-the-box without backend cold-start failures. |
| **Live Visitor Clicks (`/live-ad-feed`)** | Real browser click/skip events update posteriors and `BudgetLedger`. | `Simulate 25/100 Visitors` and `Auto-Stream` generate probabilistic Bernoulli click streams for rapid testing. |
| **Ad Copy Studio (`/ad-creation`)** | Deterministic structured brief & A/B plan builder tailored by industry, channel, and objective. | Template-driven client generation (no external LLM call required). |

---

## 🛠️ Run Locally & Execute Tests

Copy [`.env.example`](.env.example) to `backend/.env` and [`frontend/.env.example`](frontend/.env.example) to `frontend/.env.local`.

### Option 1: Docker Compose
```bash
docker compose up --build -d
```

### Option 2: Standard Local Run
```bash
# 1. Backend API (http://localhost:8000/docs)
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# 2. Frontend UI (http://localhost:3000)
cd frontend
npm install
npm run dev
```

### Run Automated Verification
```bash
# Backend test suite (17/17 tests)
cd backend && pytest -q

# Re-run reproducible benchmarks -> experiments/benchmarks/latest_benchmark_results.json
python experiments/benchmarks/run_benchmarks.py

# Frontend production build (18/18 Next.js build targets)
cd frontend && npm run build
```

---

## 📁 Repository Structure & Technical Docs

```text
NeuroRoute/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # 47 HTTP routes: Auth, Experiments, Ad Showcase, Inference, Feedback, Budgets, Analytics, Admin
│   │   ├── ml/              # Thompson Sampling, Contextual TS/LinUCB, UCB1, Graph Planner, Budget Optimizer, AST Tools, Reward Model
│   │   ├── services/        # Routing, Graph Executor, Inference/RAG, Budget Ledger, Allocation, Auto-Stream, Datasets, Audit
│   │   ├── middleware/      # Security headers, X-Request-ID, payload size caps & sliding-window rate limiter
│   │   └── models/          # SQLAlchemy ORM models (Decimal monetary precision)
│   └── tests/               # 17 Pytest tests (E2E API, Budget Concurrency, Graph Routing, ML Algorithms)
├── frontend/src/
│   ├── app/                 # 14 App Routes: /live-routing, /live-ad-feed, /budget-management, /results, /optimization,
│   │                        # /experiments, /dashboard, /analytics, /ad-creation, /promoter-guide, /admin, /login, /signup, /
│   ├── components/          # Hero, FeatureShowcase, GrowScore meter, Simulator, MultiModelComparison, AuthGate, AppShell
│   └── lib/                 # API client, CSV parser, Ad Platform benchmarks, PDF generator, Realtime sync, Standalone Runtime
├── supabase/
│   ├── migrations/          # 001–004 PostgreSQL 18 tables, RLS policies, atomic multi-hop RPCs & 7 Realtime channels
│   └── seed.sql             # Demo seed script
├── experiments/
│   ├── benchmarks/          # Reproducible benchmark runner & verified JSON results
│   └── datasets/            # Built-in 10,000 × 10 binary CTR benchmark CSV
└── docs/                    # Architecture diagrams, pitch deck, screenshots, API/ML/DB/Security/Deployment guides
```

Further documentation:
* [`docs/architecture.md`](docs/architecture.md) · [`docs/api.md`](docs/api.md) · [`docs/ml.md`](docs/ml.md) · [`docs/database.md`](docs/database.md) · [`docs/security.md`](docs/security.md) · [`docs/deployment.md`](docs/deployment.md)
