# GROWKARO × NeuroRoute (`SPECTOV_GROWKARO`)

> **Real-Time AI Advertisement Optimization, Dynamic Budget Allocation & Self-Optimizing AI Inference Architecture**  
> Built on **Next.js 15 + FastAPI + Multi-Armed Bandits / Contextual RL + Supabase PostgreSQL (18 RLS Tables)** — evolved from [`Growkaro-AI-POWERED-Advertisemnt_optimization-Managemnet_system`](https://github.com/AYUSHDHANGAR/Growkaro-AI-POWERED-Advertisemnt_optimization-Managemnet_system) into a dual-domain optimization engine.

[![Tests](https://img.shields.io/badge/Pytest-17%20Passed-10b981?style=for-the-badge)](backend/tests)
[![Next.js](https://img.shields.io/badge/Next.js%2015-14%20App%20Routes-25d6ff?style=for-the-badge)](frontend/src/app)
[![Supabase](https://img.shields.io/badge/Supabase-18%20RLS%20Tables%20%7C%207%20Realtime-74f7b6?style=for-the-badge)](supabase/migrations)
[![Mode](https://img.shields.io/badge/Mode-Local%20Mock%20%2B%20Live%20LLM-f59e0b?style=for-the-badge)](.env.example)

---

## 1. What Is GrowKaro? (Core Mission & Problem Statement 1)

**Original Capstone Origin:** *GrowKaro: AI-Powered Web Advertisement Optimization and Selection System* (Department of Computer Science & Engineering, **G.L. Bajaj Group of Institutions, Mathura**, Session 2026–27 — Group 8: `Ayush Dhangar`, `Aman Saini`, `Raghuvendra Tiwari`, `Gajendra Kumar`, supervised by `Er. Anurag Kumar Singh`).

### Problem Statement 1: Why Digital Advertisers Waste Spend
In traditional online advertising, marketers evaluate competing ads (`Ad 1` … `Ad 10`) using **static A/B testing**, locking traffic and spend into an equal uniform split ($1/K = 10\%$ per ad across 10 ads). Even after clear winning creatives emerge, losing ads continue consuming impressions throughout the entire test horizon — causing **linear $O(T)$ cumulative regret** (`1,444` missed clicks over `10,000` rounds, stagnating at `12.51%` CTR).

**GrowKaro solves real-time and static ad decisions simultaneously:**
1. **Which ad should display to the next live visitor?** *(Eliminate cold-start bias with fair A/B warmup, then exploit winning banners with RL posteriors + visitor context.)*
2. **How should campaign budget shift dynamically (`$`, `₹`)?** *(Reallocate spend toward high-CTR creatives in real time under hard floor/cap guardrails and atomic ledger locks — zero overspend.)*
3. **Which static historical model & budget split wins offline?** *(Replay `{0, 1}` CSV click logs across 5 algorithms on `/optimization`, `/results`, and `/budget-management`.)*
4. **How do Top-1 / Top-3 winners scale & get reported?** *(Live Recharts auto-visualization, **Top-1 Winner Spotlight**, 1-click **`Auto-Promote Top 3 (85% Budget)`**, and downloadable `.pdf` / `.docx` / `.tsv` audits.)*

### Implemented Advertisement Reinforcement Learning Models (`Static & Live`)
| Model Class / Code Implementation | Policy Formula | Measured CTR (`10k × 10` CSV) | Regret & Convergence | Where Used |
| :--- | :--- | :---: | :---: | :--- |
| **`StaticThompsonSamplingModel` / `OnlineThompsonSamplingPolicy`** | Samples $\theta_i \sim \text{Beta}(1 + S_i,\; 1 + N_i - S_i)$, selects $\arg\max_i \theta_i$ | **`26.17%`** (`2,617` clicks) | Regret **`78`** · Round **`184`** (`+109.2%` vs A/B) | Default RL engine for Live Ad Showcase & Static Replay |
| **`StaticUCBModel` / `OnlineUCBPolicy`** | $\bar{r}_i + \sqrt{\frac{1.5 \ln(n+1)}{N_i}}$ (optimism under uncertainty) | `21.78%` (`2,178` clicks) | Regret `517` · Round `342` | Deterministic exploration switchable live on `/live-ad-feed` |
| **`StaticEpsilonGreedyModel`** | $\varepsilon = 0.1$ uniform explore vs $0.9$ $\arg\max_i \bar{r}_i$ | `20.37%` (`2,037` clicks) | Regret `658` · Round `510` | Classic RL baseline comparison |
| **`StaticSoftmaxModel`** | $P(i) = \frac{\exp((\bar{r}_i - \max_j \bar{r}_j)/\tau)}{\sum_k \exp((\bar{r}_k - \max_j \bar{r}_j)/\tau)}$ ($\tau=0.15$) | `16.66%` (`1,666` clicks) | Regret `1,029` · Round `780` | Boltzmann probability comparison |
| **`ContextualThompsonSamplingPolicy` & `LinUCBPolicy`** | Ridge regression context vectors ($x \in \mathbb{R}^d$) over visitor intent, domain, query complexity & budget ratio | Context-adaptive | Continuous online adaptation | Contextual ad delivery (`/live-ad-feed`) & NeuroRoute AI routing (`/live-routing`) |
| **`StaticRandomBaselineModel` / Traditional A/B** | Fixed equal $1/K$ traffic split | `12.51%` (`1,251` clicks) | Regret `1,444` (never shifts) | Control baseline & Phase-1 unbiased ad warmup (`warmup_ab_rounds`) |

---

## 2. Exact Architecture Truth: Where Live Routing Is Actually Used (Ads vs. AI Inference)

To keep architecture 100% transparent for technical review: **Live Routing** (`handle_live_inference_request()` in [`routing_service.py`](backend/app/services/routing_service.py)) is the single backend orchestrator shared by **two live surfaces** (`/live-ad-feed` and `/live-routing`), while **static analysis and admin pages use separate batch/DB endpoints**.

```mermaid
flowchart TD
    UI["Frontend Pages (Next.js 15)"] --> L1["/live-ad-feed (domain = live_ads)"]
    UI --> L2["/live-routing (domain = ai_inference)"]
    UI --> ST["/optimization, /budget-management, /results (Static Mode)"]
    UI --> AD["/dashboard, /experiments, /analytics, /admin (Telemetry & DB)"]

    L1 -->|"POST /inference · /simulate-visitors · /auto-stream"| H["handle_live_inference_request()"]
    L2 -->|"POST /inference · /auto-stream"| H

    H --> P1["Shared Layer 1: OnlinePolicyRegistry (Thompson / UCB / LinUCB / Contextual Thompson)"]
    P1 --> P2["Shared Layer 2: Allocation Blend (raw_score + 0.05 * alloc_pct / 100)"]

    P2 -->|"If domain == live_ads"| A1["Ad Branch: Phase 1 A/B Warmup -> Phase 2 RL Creative Pick"]
    A1 --> A2["atomic reserve_budget -> execute_route (Ad Delivery) -> settle_budget"]
    A2 --> A3["Feedback Click {0,1} -> update bandit_state -> BudgetAllocationOptimizer Sweep / Top-3 85pct"]

    P2 -->|"If domain == ai_inference and enable_dynamic_graph"| G1["NeuroRoute 6-Stage Computational Graph (graph_executor_service.py)"]
    G1 --> G2["ComplexityEstimator -> DAG Plan (Vision/Audio, TF-IDF RAG, AST/ROI Tool, Model A-D, Verifier)"]
    G2 --> G3["Confidence Gate -> Early Termination OR Multi-Hop Auto-Escalation (init -> esc1 -> esc2)"]
    G3 --> G4["settle_budget -> Multi-Objective Reward -> update bandit_state"]

    ST --> S1["static/run & static/compare + compute_rank_budget_allocation + static/graph-benchmark"]
```

### Page-by-Page Breakdown of Real Code Wiring
| Surface / Page | Backend Orchestrator | Actually Uses Dynamic Bandit + Budget Routing? | Actually Uses 6-Stage Computational Graph? | Exact Role |
| :--- | :--- | :---: | :---: | :--- |
| **`/live-ad-feed`** | `handle_live_inference_request` (`domain="live_ads"`) | **Yes** (Full Phase 1 A/B -> Phase 2 RL + `0.05 * alloc_pct` blend + `BudgetAllocationOptimizer` + Atomic Ledger + Fallbacks) | **No** *(bypassed at `routing_service.py:161`)* | Real-time ad banner display, CTR tracking, dynamic budget allocation, Top-3 `85%` promotion, `.pdf`/`.docx`/`.tsv` exports |
| **`/live-routing`** | `handle_live_inference_request` (`domain="ai_inference"`) | **Yes** (`ContextualThompsonSamplingPolicy` / `LinUCBPolicy` / UCB + Atomic Ledger + Circuit Breakers) | **Yes** (`execute_dynamic_computational_graph`) | Dynamic AI model & tool DAG generation, confidence estimation, multi-hop auto-escalation across Routes A–D |
| **`/optimization`, `/budget-management`, `/results`** | `experiments.py` (`/static/run`, `/static/compare`, `/static/graph-benchmark`) & `dataset_service.py` | Static RL replay & rank formulas (offline batch) | Offline benchmark only (`run_self_optimizing_graph_benchmark`) | Historical `{0, 1}` CSV replay, multi-model regret comparison, 6-mode static budget planning |
| **`/dashboard`, `/experiments`, `/analytics`, `/admin`, `/ad-creation`, `/promoter-guide`** | Standard CRUD / Analytics APIs (`experiments.py`, `budgets.py`, `auth.py`) | Inspect/manage live experiments & ledger rows | Views persisted `GraphExecutionTrace` logs | Multi-tenant workspaces, allocation rollback/history, guides |

---

## 3. Problem Statement 2: NeuroRoute — Self-Optimizing AI Inference Architecture

### Problem & Challenge
Modern AI systems lock every query onto a rigid pipeline (`Input → Large Model → Output`). Simple factual queries waste money and latency on heavy models, while high-risk or multi-step queries fail without retrieval, deterministic tools, or cross-verification.

**NeuroRoute solves all 7 required dynamic inference decisions per query inside [`graph_planner.py`](backend/app/ml/graph_planner.py) and [`graph_executor_service.py`](backend/app/services/graph_executor_service.py):**

```mermaid
flowchart LR
    A["Input Prompt and Modalities"] --> B["ComplexityEstimator.assess()"]
    B --> C{"ComputationalGraphPlanner.build_plan()"}
    C -->|"Easy < 0.35"| D["Route A: Small Fast Model (~120 ms)"]
    C -->|"Moderate < 0.70"| E["Optional Vision/Audio + TF-IDF RAG + AST/ROI Tool -> Route B"]
    C -->|"High Risk >= 0.70"| F["Vision/Audio + RAG + Tool -> Reasoning + Verifier Gate (Route C/D)"]
    D --> G["estimate_execution_confidence()"]
    E --> G
    F --> G
    G -->|"conf >= threshold"| H["Early Termination"]
    G -->|"conf < threshold"| I["Atomic Step Reservation (esc1/esc2) -> Auto-Escalate Tier"]
    I --> G
```

| Required Challenge Question | Exact Implementation in NeuroRoute |
| :--- | :--- |
| **1. Which model should run?** | `ComplexityEstimator` + `ComputationalGraphPlanner` picks `small` (`route-a-small`), `medium` (`route-b-rag`), or `reasoning` (`route-c-reasoning`), informed by `OnlinePolicyRegistry` (`bandit_preferred_route_key`) and `latency_constraint_ms` SLA. |
| **2. Whether retrieval is necessary?** | Keyword cues + `requires_retrieval` flag invoke `retrieve_rag_context()` ([`inference_service.py`](backend/app/services/inference_service.py)) using real TF-cosine similarity across `_RAG_CORPUS`. |
| **3. Whether vision/audio processing is required?** | Backend `ComplexityEstimator` detects both **`vision` and `audio`** (`needs_vision`, `needs_audio` via flags or prompt cues like `screenshot`/`chart`/`audio`/`transcript`) and plans `VisionAudioProcessor` (`multimodal` node). *Transparency note:* `/live-routing` UI exposes the `Vision` toggle explicitly while audio cues work via prompt text, and `VisionAudioProcessor` models latency/cost scheduling rather than external CLIP/Whisper weights. |
| **4. Whether an external tool should be invoked?** | Detects arithmetic expressions or `spend=... revenue=...` queries and executes **AST-safe Python math & ROI tools** ([`tools.py`](backend/app/ml/tools.py), zero `eval()`). |
| **5. Whether another model should verify the result?** | High-risk queries (`complexity >= 0.70` or `risk_level == "high"`) attach `verifier` (`route-d-verified`, Cross-Verification & Safety Gate when `latency_constraint_ms >= 1500`). |
| **6. How much computational budget should be allocated?** | Assigns dynamic tier budget caps (`$0.005` easy, `$0.025` moderate, `$0.08` high-risk) clamped by remaining balance, and atomically reserves every hop (`step_tag`: `init`, `esc1`, `esc2`) via [`budget_service.py`](backend/app/services/budget_service.py). |
| **7. When the system should stop reasoning?** | `estimate_execution_confidence()` checks capability alignment, RAG grounding, tool validity, and verification — terminating early if `confidence >= confidence_threshold` (`early_termination_confident`), or auto-escalating up to `max_escalations` (`esc1`, `esc2`). |

### Tiers & Multi-Objective Reward
* **Routing Tiers:** Easy (`~120 ms`, Small Model `$0.0012`) · Moderate (`~600 ms`, RAG/Tool + Medium Model) · High-Risk (`~2.5 s`, Multi-Component + Cross-Verification Gate).
* **Multi-Objective Reward ([`reward_model.py`](backend/app/ml/reward_model.py)):**
  $$R = 0.60 \cdot \text{Quality} - 0.15 \cdot \min\left(1, \frac{\text{Latency}}{4000}\right) - 0.20 \cdot \min\left(1, \frac{\text{Cost}}{\$0.05}\right) - 0.35 \cdot \text{FailureFlag}$$
  *(Enforces quality safety gate `quality_threshold = 0.45`: low-quality or failed runs receive $\le -0.05$ regardless of low latency/cost.)*

---

## 4. Dynamic Budget Allocation System (Static & Live Atomic Ledger)

GROWKARO × NeuroRoute protects campaign and inference budgets across **two layers**:

```mermaid
flowchart LR
    A["Budget Allocation Engine"] --> B{"Mode"}
    B -->|"Static CSV Mode (/budget-management)"| C["compute_rank_budget_allocation (6 RL Formulas)"]
    C --> D["Normalized 100pct Split Across K Ads"]
    B -->|"Live Mode (/live-ad-feed and /live-routing)"| E["Phase 1 Equal A/B -> Phase 2 Online RL Posteriors"]
    E --> F["BudgetAllocationOptimizer (5pct Floor, 75pct Cap, 20pct Max Step)"]
    F --> G["Exact Decimal 100.0000 Split or 1-Click Top-3 85pct Promote"]
    G --> H["budget_service Reserve -> Settle Ledger (SQLite / Postgres)"]
```

### A. Static CSV Formulas (`compute_rank_budget_allocation` in [`dataset_service.py`](backend/app/services/dataset_service.py))
* **Thompson Sampling:** $(\text{ctr\_pct}_i)^{1.8} \times (k - \text{rank}_i)^{1.5}$ *(heavily concentrates budget on top statistical winners)*
* **UCB1:** $\text{ctr\_pct}_i \times (k - \text{rank}_i)$
* **Epsilon-Greedy:** `9.0` for Rank 1 (`rank == 0`), `1.0 / max(1, k - 1)` for all other arms
* **Softmax:** $\exp(\min(\text{ctr\_pct}_i / 2.0,\; 20.0))$
* **Rank-Weighted:** $k - \text{rank}_i$
* **Traditional A/B:** `1.0` *(uniform `100% / k` baseline)*

### B. Live Online Guardrails & Atomic Ledger ([`budget_optimizer.py`](backend/app/ml/budget_optimizer.py), [`budget_service.py`](backend/app/services/budget_service.py))
1. **Constrained Rebalancing:** `BudgetAllocationOptimizer.compute_candidate_allocation()` enforces `min_exploration_pct = 0.05` (`5%` floor so under-sampled creatives never starve), `max_route_allocation_pct = 0.75` (`75%` ceiling), `max_step_delta_pct = 20.0` (`20%` per-step damping), and exact `Decimal("100.0000")` normalization.
2. **One-Click Top-3 Promotion (`/live-ad-feed`):** Pools **`85%`** across the Top-3 highest-CTR creatives (`40%`, `27%`, `18%` when `> 3` creatives exist) and reserves **`15%`** across the rest.
3. **Zero-Overspend Double-Entry Ledger:** `reserve_budget()` & `settle_budget()` verify idempotency keys (`reserve:<req_id>[:step_tag]`), daily caps, `per_request_cost_limit`, `per_route_caps`, and SQL check `chk_budget_never_overspent` (`spent_amount + reserved_amount <= total_budget + 0.000001`).

---

## 5. End-to-End Case Study: Coca-Cola 10-Ad Campaign (Static RL + Live Ad Display)

Suppose **Coca-Cola** prepares **10 distinct ads (`Ad 1` – `Ad 10`)** across sports combos, summer reels, zero-sugar banners, and festive offers *(the walkthrough below illustrates how Coca-Cola uses the platform end-to-end; `10k × 10` CTR metrics are from the verified CSV benchmark in Section 6)*:

![Coca-Cola 10-Ad Optimization Case Study](docs/chart_cocacola_case_study.png)

```mermaid
flowchart TD
    CC["Coca-Cola Launches 10 Ads (Ad 1 to Ad 10)"] --> M1["Mode 1: Historical Static Check"]
    CC --> M2["Mode 2: Live Ad Showcase"]

    M1 --> S1["Upload 10-Ad Binary Click CSV"]
    S1 --> S2["Replay Thompson, UCB1, Epsilon-Greedy, Softmax vs A/B"]
    S2 --> S3["Thompson Wins: 26.17pct CTR vs 12.51pct A/B -> Rank Split"]

    M2 --> L1["Upload 10 Visual Ad Creatives + Set INR/USD Budget"]
    L1 --> L2["Phase 1: Initial A/B Testing (Equal Traffic across Ad 1..10)"]
    L2 --> L3["Auto Handoff (ab_to_rl_handoff) -> Phase 2: Thompson / Contextual RL"]
    L3 --> L4["Visitor Arrives -> Serve Highest Score + 0.05*alloc -> Click Updates Beta"]
    L4 --> L5["Auto Rebalance + Top-1 Winner Spotlight + Top-3 85pct Promotion"]
    L5 --> L6["Live Recharts Auto-Visualization + Export PDF / DOCX / TSV"]
```

1. **Historical Static Validation (`/optimization`, `/results`, `/budget-management`):** Uploads a `{0, 1}` CSV -> proves Equal A/B achieves `12.51%` CTR (`1,444` regret) while **Thompson Sampling** hits **`26.17%` CTR** (`78` regret, ~round `184`) -> outputs exact campaign budget shares.
2. **Live Ad Upload & Fair Phase 1 A/B Warmup (`/live-ad-feed`):** Uploads 10 ad creatives (`3 × N = 30` initial warmup impressions cycle uniformly so zero creative is starved at cold start).
3. **Phase 2 Live RL Display + Rebalance:** Automatically transitions (`ab_to_rl_handoff`) to `thompson_sampling` / `ucb` / `contextual_thompson_sampling`. Each `Serve Next Live Visitor`, `Simulate 25/100 Visitors`, `Auto-Stream`, or human click on **Click Ad (+1 Conversion)** updates `Beta(alpha, beta)`, recalculates allocation percentages (`Policy vN / Alloc vM`), and updates live **Recharts `BarChart`** visualizations automatically.
4. **Top-1 Spotlight, Top-3 Promotion & Exports:** Highlights the #1 winning Coca-Cola banner, concentrates **`85%`** spend behind Top-3 via 1-click promotion, and exports `.pdf`, `.docx`, or `.tsv` reports after `100+` impressions.

---

## 6. Verified Measurable Results & Benchmarks

### A. GrowKaro Ad Optimization (`10,000 × 10` Historical CTR Dataset)
Source: [`experiments/datasets/advertisement_ctr_binary.csv`](experiments/datasets/advertisement_ctr_binary.csv) & [`bandit-algorithms.js`](frontend/src/lib/bandit-algorithms.js)

| Algorithm | CTR (%) | Total Clicks | Cumulative Regret | Best Ad Share | Lift vs. Static A/B |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Thompson Sampling (Bayesian RL)** | **`26.17%`** | **`2,617`** | **`78`** | `89.4%` (`Ad 5`) | **`+109.2%`** |
| **UCB1 (Deterministic RL)** | `21.78%` | `2,178` | `517` | `72.8%` (`Ad 5`) | `+74.1%` |
| **Epsilon-Greedy ($\epsilon = 0.1$)** | `20.37%` | `2,037` | `658` | `68.2%` (`Ad 8`) | `+62.8%` |
| **Softmax (Boltzmann)** | `16.66%` | `1,666` | `1,029` | `54.1%` (`Ad 5`) | `+33.2%` |
| **Traditional A/B Testing** | `12.51%` | `1,251` | `1,444` | `10.0%` | Baseline (`0%`) |

### B. NeuroRoute Self-Optimizing Graph vs. Fixed Pipelines (`300` Mixed Queries, `$3.00` Budget Cap, `seed=42`)
Source: [`run_self_optimizing_graph_benchmark`](backend/app/ml/simulation.py) (`/api/v1/static/graph-benchmark`)

| Pipeline Strategy | Avg Quality | Avg Latency | Total Cost | Success Rate | Budget Used | Cumulative Reward |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `fixed_small_only` | `0.5802` | `120.0 ms` | `$0.3600` | `49.67%` | `12.0%` | `2.76` |
| `fixed_medium_rag` | `0.8359` | `600.0 ms` | `$1.4100` | `100.0%` | `47.0%` | `138.08` |
| `fixed_large_verified` | `0.4805` | `1282.35 ms` | `$2.9835` | `51.0%` | `99.45%` *(exhausted)* | `-61.15` |
| **`neuroroute_self_optimizing_graph`** | **`0.9034`** | `811.83 ms` | `$2.0318` | **`100.0%`** | `67.73%` | **`145.36 (+5.27% Lift)`** |

> Running `fixed_large_verified` on every input exhausts the `$3.00` cap at `51%` completion (`-61.15` reward). NeuroRoute early-terminates **94.33%** of queries, escalates **5.67%**, and achieves `0.9034` quality with `100%` completion.

---

## 7. Live System Screenshots (Verified Browser Run)

### 1. Live Website Ad Creative Optimizer & Rebalanced CTR Leaderboard (`/live-ad-feed`)
![Live Ad Feed CTR Rebalance](docs/screenshots/SS2_LiveAdFeed_CTR_Rebalance.png)

### 2. Top-1 Thompson Winner Spotlight & Top-3 85% Promotion Board (`/live-ad-feed`)
![Top-1 Winner and Top-3 Promotion Board](docs/screenshots/SS4_Top1_Winner_And_Top3_Promotion.png)

### 3. GrowKaro Multi-Model RL vs. Traditional A/B Benchmark (`/optimization`)
![Optimization RL vs AB Comparison](docs/screenshots/SS3_Optimization_RL_Benchmark.png)

### 4. NeuroRoute Self-Optimizing Graph & Multi-Hop Auto-Escalation (`/live-routing`)
![Live Routing Auto-Escalation](docs/screenshots/SS1_LiveRouting_AutoEscalation.png)

---

## 8. Live Supabase PostgreSQL Database (`GrowKaro` — 18 RLS Tables, 7 Realtime Streams)

The provisioned Supabase PostgreSQL schema ([`001`](supabase/migrations/001_initial_schema.sql), [`002`](supabase/migrations/002_rls_and_functions.sql), [`003`](supabase/migrations/003_dynamic_graph_and_automation.sql)) defines **18 tenant-isolated tables** protected by RLS helpers (`public.is_org_member(uuid)` and `public.is_org_admin(uuid)`), atomic PL/pgSQL budget locks (`reserve_experiment_budget()`, `reserve_experiment_budget_multihop()`), and **7 Realtime publication tables**. *(Local FastAPI defaults to SQLite WAL via `DATABASE_URL` in `backend/.env` until the remote Supabase password URI is supplied.)*

```mermaid
erDiagram
    organizations ||--o{ organization_members : "contains"
    users_profiles ||--o{ organization_members : "joins"
    organizations ||--o{ datasets : "owns"
    datasets ||--o{ static_experiment_runs : "replays"
    organizations ||--o{ experiments : "scopes"
    experiments ||--o{ inference_routes : "configures"
    experiments ||--o{ inference_requests : "receives"
    inference_requests ||--o{ inference_results : "produces"
    inference_requests ||--o{ graph_execution_traces : "traces hops"
    inference_requests ||--o{ feedback_events : "records clicks"
    experiments ||--|| budgets : "enforces limits"
    budgets ||--o{ budget_ledger : "debits and settles"
    experiments ||--o{ route_allocations : "tracks shares"
    experiments ||--o{ bandit_state : "persists posteriors"
    experiments ||--o{ optimization_runs : "logs rebalances"
    experiments ||--o{ live_ctr_automation_events : "audits sweeps"
    organizations ||--o{ audit_logs : "records security events"
```

| Domain | Tables (`18` Total) | Key Role |
| :--- | :--- | :--- |
| **Auth & Tenant Isolation (`3`)** | `users_profiles`, `organizations`, `organization_members` | Org-scoped signup, RBAC, RLS isolation via `is_org_member()`. |
| **Static Dataset & Replay (`2`)** | `datasets`, `static_experiment_runs` | Validated `{0, 1}` CSV metadata and static RL replay comparisons. |
| **Experiments & Routing (`6`)** | `experiments`, `inference_routes`, `inference_requests`, `inference_results`, `feedback_events`, `graph_execution_traces` | Stores campaign/model domains (`live_ads` / `ai_inference`), uploaded creative configs, arm picks, click feedback, and graph escalation traces. |
| **Online RL & Atomic Budget (`6`)** | `bandit_state`, `budgets`, `route_allocations`, `budget_ledger`, `optimization_runs`, `live_ctr_automation_events` | Persists Beta posteriors, LinUCB matrices, idempotent ledger (`idx_ledger_idempotency`), `Policy/Alloc` versions, and CTR sweeps. |
| **Security Audit (`1`)** | `audit_logs` | Organization admin audit trail (`is_org_admin()` policy). |

**7 Supabase Realtime Tables (`supabase_realtime`):** `budgets`, `inference_requests`, `inference_results`, `optimization_runs`, `route_allocations`, `graph_execution_traces`, `live_ctr_automation_events`.

---

## 9. Hackathon Engineering Transparency (Real Logic vs. Simulated / Configurable Adapters)

* **100% Real & Persisted:** Multi-armed & contextual bandit math (`OnlineThompsonSamplingPolicy`, `OnlineUCBPolicy`, `LinUCBPolicy`, `ContextualThompsonSamplingPolicy`), 6-stage `ComplexityEstimator` + `ComputationalGraphPlanner`, confidence escalation loop, safe AST/ROI calculator (`tools.py`), TF-cosine RAG (`retrieve_rag_context`), atomic double-entry `BudgetLedger`, Top-3 `85%` allocation controller, multi-tenant JWT/org isolation, CSV validator, `.pdf`/`.docx`/`.tsv` exports, and **17/17 passing backend tests (`pytest -v`)**.
* **Explicitly Configurable Mock / Simulation Layer:**
  * `NEUROROUTE_PROVIDER_MODE=mock` uses deterministic latency/quality adapters (`deterministic_mock`) by default; live OpenAI & Gemini adapters in [`inference_service.py`](backend/app/services/inference_service.py) activate when `NEUROROUTE_PROVIDER_MODE=live` and keys are configured.
  * `VisionAudioProcessor` in [`graph_executor_service.py`](backend/app/services/graph_executor_service.py) models multimodal latency & cost scheduling rather than running external image/speech neural encoders.
  * `Auto-Stream` and `Simulate 25/100 Visitors` synthesize realistic binary clicks (`rng.random() < true_p`), while **Click Ad (+1 Conversion)** / **Skip** record real user interactions.
  * Local FastAPI dev runs against SQLite WAL unless `DATABASE_URL` in `backend/.env` is switched to your Supabase Postgres URI.

---

## 10. Exact Codebase Implementation Map

| Layer | File(s) | Key Functions & Classes |
| :--- | :--- | :--- |
| **Unified Live Orchestrator** | [`routing_service.py`](backend/app/services/routing_service.py) | `handle_live_inference_request()` (Phase 1 A/B warmup -> Phase 2 RL + `0.05 * alloc_pct` blend -> forks `live_ads` vs `ai_inference` graph) |
| **NeuroRoute Graph Planner & Executor** | [`graph_planner.py`](backend/app/ml/graph_planner.py), [`graph_executor_service.py`](backend/app/services/graph_executor_service.py), [`tools.py`](backend/app/ml/tools.py) | `ComplexityEstimator.assess()`, `ComputationalGraphPlanner.build_plan()`, `estimate_execution_confidence()`, `execute_dynamic_computational_graph()`, `run_deterministic_external_tool()` |
| **Online & Static RL Engines** | [`contextual_bandit.py`](backend/app/ml/contextual_bandit.py), [`thompson_sampling.py`](backend/app/ml/thompson_sampling.py), [`ucb.py`](backend/app/ml/ucb.py), [`simulation.py`](backend/app/ml/simulation.py), [`policy_registry.py`](backend/app/ml/policy_registry.py) | `ContextualThompsonSamplingPolicy`, `LinUCBPolicy`, `OnlineThompsonSamplingPolicy`, `OnlineUCBPolicy`, `StaticThompsonSamplingModel`, `StaticUCBModel`, `run_self_optimizing_graph_benchmark()` |
| **Budget & Rebalance Engine** | [`budget_optimizer.py`](backend/app/ml/budget_optimizer.py), [`budget_service.py`](backend/app/services/budget_service.py), [`allocation_service.py`](backend/app/services/allocation_service.py), [`dataset_service.py`](backend/app/services/dataset_service.py) | `BudgetAllocationOptimizer.compute_candidate_allocation()`, `reserve_budget()`, `settle_budget()`, `run_optimization_checkpoint()`, `compute_rank_budget_allocation()` |
| **API & Streaming Automation** | [`routes.py`](backend/app/api/v1/routes.py), [`inference.py`](backend/app/api/v1/inference.py), [`experiments.py`](backend/app/api/v1/experiments.py), [`budgets.py`](backend/app/api/v1/budgets.py), [`auto_stream_service.py`](backend/app/services/auto_stream_service.py) | `/ad-showcase/upload`, `/ad-showcase/sample-creatives`, `/simulate-visitors`, `/allocation/optimize`, `/automation/ctr-sweep`, `/report.pdf`, `.docx`, `.tsv` |
| **Next.js 15 App** | [`live-ad-feed/page.jsx`](frontend/src/app/live-ad-feed/page.jsx), [`live-routing/page.jsx`](frontend/src/app/live-routing/page.jsx), [`optimization/page.jsx`](frontend/src/app/optimization/page.jsx), [`budget-management/page.jsx`](frontend/src/app/budget-management/page.jsx), [`bandit-algorithms.js`](frontend/src/lib/bandit-algorithms.js) | Live Ad Showcase & Top-3 board, NeuroRoute Graph UI, Static RL benchmark UI, 6-mode campaign planner |

---

## 11. Quick Start, Pitch Decks & 5-Minute Live Demo Flow

### Run Locally (Windows PowerShell)
```powershell
# 1. Start FastAPI Backend (http://127.0.0.1:8000/docs)
cd d:\GROWKARO\NeuroRoute\backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload

# 2. Start Next.js 15 Frontend (http://localhost:3000)
cd d:\GROWKARO\NeuroRoute\frontend
npm install; npm run dev

# 3. Verify Backend & Frontend Build
cd d:\GROWKARO\NeuroRoute\backend; .\.venv\Scripts\pytest.exe -v
cd d:\GROWKARO\NeuroRoute\frontend; npm run build
```

### Pitch & Architecture Docs (`docs/`)
* [`GROWKARO_SPECTOV_Architecture_And_Demo_Guide.docx`](docs/GROWKARO_SPECTOV_Architecture_And_Demo_Guide.docx) — Full architecture walkthrough, judge Q&A, and 5-minute Hinglish video script.
* [`GROWKARO_SPECTOV_Presentation.pptx`](docs/GROWKARO_SPECTOV_Presentation.pptx) — 13-slide executive hackathon deck.
* [`GROWKARO_Hinglish_All_18_QA_Live_Guide.pptx`](docs/GROWKARO_Hinglish_All_18_QA_Live_Guide.pptx) — 14-slide Hinglish walkthrough answering 18 technical & judge Q&As.

### 5-Minute Demo Sequence
1. **`0:00 – 0:45` Problem Hook (`/`)**: Fixed A/B spend waste vs **GrowKaro** + fixed LLM pipeline waste vs **NeuroRoute**.
2. **`0:45 – 2:35` Live Ad Display & Budget Shifting (`/live-ad-feed`)**: Upload **5–10 ad banners** -> watch **Phase 1 Equal A/B** -> **Simulate 100 Visitors** -> transition to **Phase 2 Thompson Sampling** -> inspect **Top-1 Winner Spotlight**, click **`Auto-Promote Top 3 (85% Budget)`**, switch live to **UCB1**, and export **`.docx` / `.tsv`**.
3. **`2:35 – 4:10` NeuroRoute Self-Optimizing Graph (`/live-routing`)**: Trigger **Easy (~120 ms)**, **Moderate RAG + AST Tool (~600 ms)**, **High-Risk Vision + Verifier (~2.5 s)**, and **Auto-Escalation (`esc1` -> `esc2`)**.
4. **`4:10 – 5:00` Benchmarks & Supabase Multi-Tenant Proof (`/optimization`, `/budget-management`, `/admin`)**: Show **`26.17%` Thompson vs `12.51%` A/B** (`10k × 10`), **`+5.27%` Graph Reward Lift**, and isolated workspaces (`17/17` pytest passing, 18 RLS tables).
