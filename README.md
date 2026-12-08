<div align="center">

<h1>GROWKARO × NeuroRoute</h1>
<p><b>AI-Powered Live Advertisement Display, Dynamic Budget Optimization &amp; Self-Optimizing AI Routing</b></p>
<p><i>Stop wasting campaign budget on losing ads — and stop wasting expensive AI models on simple queries.</i></p>

<p>
  <a href="https://spectov-growkaro.vercel.app"><b>🌐 Live App (Vercel)</b></a> ·
  <a href="YOUR_YOUTUBE_VIDEO_LINK_HERE"><b>🎥 Demo Video (YouTube) — Add Link</b></a> ·
  <a href="docs/GROWKARO_NeuroRoute_Pitch_Deck.pptx"><b>📊 10-Slide Pitch PPT</b></a>
</p>
<p>
  <a href="#-how-live-optimization-live-budget-allocation--live-ad-display-actually-work"><b>Live System</b></a> ·
  <a href="#-how-the-static-system-works"><b>Static System</b></a> ·
  <a href="#-real-example-coca-cola-10-ad-campaign"><b>Coca-Cola Example</b></a> ·
  <a href="#-live-app-screenshots"><b>Screenshots</b></a> ·
  <a href="#-architecture--supabase-database"><b>Architecture</b></a>
</p>

[![Pytest](https://img.shields.io/badge/Backend%20Tests-17%20Passed-10b981?style=for-the-badge)](backend/tests)
[![Next.js](https://img.shields.io/badge/Next.js%2015-Full--Stack%20UI-25d6ff?style=for-the-badge)](frontend/src/app)
[![Supabase](https://img.shields.io/badge/Supabase-18%20RLS%20Tables%20%7C%207%20Realtime-74f7b6?style=for-the-badge)](supabase/migrations)
[![Lift](https://img.shields.io/badge/Ad%20CTR%20Lift-%2B109.2%25%20vs%20A%2FB-f59e0b?style=for-the-badge)](#-verified-benchmarks)

</div>

<br>

![GROWKARO x NeuroRoute End-to-End Architecture](docs/architecture_live_ad_routing.png)

> **Sole Creator & Author:** **Ayush Dhangar** (`SPECTOV_GROWKARO`)  
> **🌐 Live App (Vercel):** [`https://spectov-growkaro.vercel.app`](https://spectov-growkaro.vercel.app) &nbsp;|&nbsp; **🎥 YouTube Walkthrough:** `ADD_YOUR_YOUTUBE_URL_HERE` &nbsp;|&nbsp; **📊 Deck:** [`GROWKARO_NeuroRoute_Pitch_Deck.pptx`](docs/GROWKARO_NeuroRoute_Pitch_Deck.pptx)

---

## 💡 The Problem & Idea (Explained in Plain English)

### 1. Why Online Ads Waste Money (**GrowKaro**)
Imagine launching **10 different banner ads** online with a total budget of **`$1,000`**.
* **The Old Way (Equal A/B Testing):** Gives every ad the same `10%` traffic and same `$100` budget from start to finish. Even when **7 ads barely get any clicks**, the system keeps showing them and burning money — averaging just **`12.51%` CTR** over `10,000` impressions.
* **Our Solution (Smart Learning):** **GrowKaro** works like an attentive shopkeeper. First, it gives all ads an equal starter test so none are ignored. Then, with every live click, it learns which ads people actually want, **shows the winners automatically**, and **moves budget away from underperformers** — lifting CTR to **`26.17%` (more than 2× extra clicks)**.

### 2. Why AI Systems Waste Time & Compute (**NeuroRoute**)
Sending *"What is HTTP 200?"* to a large reasoning AI is like asking a senior surgeon to put on a band-aid.
* **Our Solution:** **NeuroRoute** checks how difficult each question is first — routing simple prompts to a fast small model (`~120 ms`), adding search or safe math tools only when needed (`~600 ms`), and invoking deep reasoning + double-checking (`~2.5 s`) only on high-risk tasks.

---

## ⚡ Live System vs. Static System (At a Glance)

| Feature | **Live System (`/live-ad-feed` & `/live-routing`)** | **Static System (`/results`, `/optimization`, `/budget-management`)** |
| :--- | :--- | :--- |
| **When to use it** | When live visitors or queries are arriving right now | Before spending money — replay past campaign files safely offline |
| **What you give it** | Upload **5–10 ad banner images** + set a budget, or send AI queries | Upload a historical `{0, 1}` click CSV/XLSX file (or enter ad counts manually) |
| **How it decides** | Fair A/B starter phase -> Switches to AI learning -> Picks winner & moves budget every click | Tests 5 AI strategies side-by-side against Equal A/B testing |
| **What you get** | Live winning ad banner displayed, live shifting charts, Top-1 Spotlight, Top-3 `85%` promote, PDF/Word/TSV exports | Winning ad rankings, regret reduction charts, and exact rupee/dollar (`₹` / `$`) budget splits |

---

## 🎯 How Live Optimization, Live Budget Allocation & Live Ad Display Actually Work

Both **Live Website Ad Display (`/live-ad-feed`)** and **Live AI Model Routing (`/live-routing`)** share the same real-time orchestration pipeline (`handle_live_inference_request` in [`routing_service.py`](backend/app/services/routing_service.py), mirrored on Vercel in [`standalone-backend.js`](frontend/src/lib/standalone-backend.js)).

### Live Execution Sequence (Every Visitor Request)

```mermaid
sequenceDiagram
    participant V as Live Visitor / Browser
    participant R as Live Orchestrator (Phase 1 / Phase 2 RL)
    participant B as Atomic BudgetLedger
    participant O as BudgetOptimizer + Recharts UI

    V->>R: Visit Page / Serve Next Ad or Prompt
    alt Phase 1: Initial A/B Warmup (obs < warmup_ab_rounds)
        R->>R: Rotate creatives evenly (obs % N) -> Unbiased data
    else Phase 2: Live RL Optimization (after ab_to_rl_handoff)
        R->>R: Score arms via Thompson Beta(a,b) / UCB1 / LinUCB + 0.05 x Alloc%
    end
    R->>B: reserve_budget() (Checks total, daily & route caps -> fallback if tight)
    B-->>V: Displays Winning Visual Ad Banner (or AI Graph Output)
    V->>R: Visitor Click (+1) or Skip (0) -> settle_budget()
    R->>O: Update Beta Posterior (alpha+1 or beta+1) -> Bump Policy vN
    O-->>V: Rebalance [5% Floor..75% Cap] / Top-3 85% + Live Chart Refresh
```

### Step-by-Step Breakdown of Actual Runtime Working

#### 1. Phase 1 -> Phase 2 Live Ad Display Decision (`/live-ad-feed`)
* **Fair Cold-Start Warmup (`initial_ab_testing`):** When **5–10 ad banners** are uploaded (or loaded via 6 sample creatives), the first `warmup_ab_rounds` (`12–30` impressions) cycle equally across all active banners (`observations_count % available_routes.length`) so no creative fails just from early bad luck.
* **Automatic RL Handoff (`ab_to_rl_handoff` -> `rl_live_optimization`):** Once warmup completes, traffic immediately enters Phase 2 using whichever RL model is active:
  * **Thompson Sampling:** Samples $\theta_i \sim \text{Beta}(\alpha_i, \beta_i)$ — winners with more clicks draw higher samples much more often.
  * **UCB1:** Computes empirical reward + exploration bonus $\bar{r}_i + \sqrt{\frac{1.5 \ln(n+1)}{N_i}}$.
  * **Contextual Thompson / LinUCB:** Matches visitor segment context (`High-Intent Shopper`, `Mobile Social Scroller`, `Comparison Reader`, `Repeat Site Visitor`) against each creative's intent fit + posterior uncertainty.
  * **Epsilon-Greedy & Softmax:** Respectively keep `10%` uniform exploration or Boltzmann temperature weights ($\tau = 0.15$).
* **Allocation-Blended Display Selection:** Each creative's final rank adds `0.05 × (Current Budget Share % / 100)` to its RL policy score — displaying the highest-scoring visual banner directly inside the website ad slot.

#### 2. Instant Click `{0, 1}` Brain Update & Live Charts
* Every manual **Click Ad (+1 Conversion)** (or batch `Simulate 25/100 Visitors` / `Auto-Stream`) triggers `record_feedback_and_update_policy()`:
  * **Click (`reward = +0.95`):** Increments Bayesian `alpha += 1` (`live_ctr_pct` increases).
  * **Skip (`reward = -0.05`):** Increments Bayesian `beta += 1`.
* `policy_version` (`Policy vN`) updates immediately, refreshing Recharts bar charts (`Live CTR %` vs `Budget Share %`) and updating the **Top-1 Winner Spotlight**.

#### 3. Live Budget Allocation & Zero-Overspend Lock ([`budget_optimizer.py`](backend/app/ml/budget_optimizer.py), [`budget_service.py`](backend/app/services/budget_service.py))
* **Before Every Single Impression (`reserve_budget` -> `settle_budget`):** Estimated CPC/query cost is atomically reserved in `BudgetLedger`. If any ad hits daily, total, or per-route caps, routing automatically switches to the cheapest `is_fallback` ad (or returns a safe zero-cost `budget_fallback`) — never overspending `$0.01`.
* **Automatic & Manual Rebalancing (`Alloc vM`):** At handoff (`ab_to_rl_handoff`), every observation checkpoint (`5`/`15` impressions), every 5 ticks of `Auto-Stream` (`auto_stream_ctr_sweep`), or manual **Rebalance**, `BudgetAllocationOptimizer` shifts spend percentages via damped softmax inside **`[5% minimum floor .. 75% maximum cap]`** (`20%` max step shift per rebalance, exact `100.0000%` sum).
* **1-Click Top-3 Scaling & Exports:** Clicking **`Auto-Promote Top 3 (85% Budget)`** allocates `[40%, 27%, 18%]` directly onto the Top 3 creatives (`15%` reserved for exploration), and full campaign audits download immediately as **`.pdf`**, **`.docx`**, or **`.tsv`**.

#### 4. Live NeuroRoute Computational Graph (`/live-routing`) & Vercel Serverless Runtime
* While `/live-ad-feed` routes **visual ads** via bandits + budget allocations, `/live-routing` (`domain = "ai_inference"`) adds NeuroRoute's **6-Stage Computational Graph** on top of the exact same bandit & budget ledger:

| Complexity Level | What NeuroRoute Runs Live | Target Speed |
| :--- | :--- | :---: |
| **Easy Query** | Small Fast Model (`route-a-small`) only — skips search, tools & verifier | `~120 ms` |
| **Moderate Query** | TF-IDF Knowledge Search (`RAG`) + Safe Math/ROI Calculator (`AST Tool`) + Medium Model (`route-b-rag`) | `~600 ms` |
| **High-Risk / Visual Query** | Visual Encoder + Knowledge Search + Safe Tool + Reasoning Model (`route-c-reasoning`) + Cross-Verifier (`route-d-verified`) | `~2.5 s` |
| **Low-Confidence Query** | Confidence gate detects low certainty -> atomically reserves extra hop budget -> **Auto-Escalates (`esc1` -> `esc2`)** | Adaptive |
* **How Vercel Runs Everything Live (`https://spectov-growkaro.vercel.app`):** Next.js serves the UI statically, forwards requests to an external FastAPI server via `/api/v1/[...slug]` when `BACKEND_API_URL` is configured, and runs a full persistent **Standalone RL + Graph + Ledger Engine** ([`standalone-backend.js`](frontend/src/lib/standalone-backend.js)) seamlessly when hosted serverlessly on Vercel without external API dependencies — keeping Circuit Breakers, Auto-Escalation, Visitor Simulation, Budget Promotion, and File Exports active live 24/7.

---

## 📊 How the Static System Works (`/results`, `/optimization`, `/budget-management`)

If you already have past ad numbers (or want to test strategies offline before spending real money):
1. **Upload Your Click Data (`/results`):** Upload a `{0, 1}` CSV/XLSX click matrix (where `1` = click, `0` = no click) or use the built-in `10,000 × 10` dataset ([`advertisement_ctr_binary.csv`](experiments/datasets/advertisement_ctr_binary.csv)).
2. **Compare 5 Decision Strategies (`/optimization`):** Replays **Thompson Sampling**, **UCB1**, **Epsilon-Greedy**, **Softmax**, and **Traditional A/B Testing** round by round ([`simulation.py`](backend/app/ml/simulation.py)) to show clicks gained and wasted spend avoided.
3. **Generate a Campaign Budget Plan (`/budget-management`):** Enter your total budget (`$` or `₹`) and choose any of the 6 allocation modes (`compute_rank_budget_allocation` in [`dataset_service.py`](backend/app/services/dataset_service.py)) to divide money across ranked ads automatically.

---

## 🥤 Real Example: Coca-Cola 10-Ad Campaign

Suppose **Coca-Cola** launches **10 creatives (`Ad 1` – `Ad 10`)** across match-day combos, summer reels, and zero-sugar banners *(illustrative walkthrough showing how the `10k × 10` model behavior and live showcase loop apply)*:

![Coca-Cola 10-Ad Optimization Case Study](docs/chart_cocacola_case_study.png)

1. **Equal A/B Wastes Money:** Giving all 10 ads `10%` each leaves 7 weak creatives burning budget equally (`12.51%` benchmark CTR).
2. **Live Warmup -> Smart Shift:** In `/live-ad-feed`, Coca-Cola uploads all 10 visuals. Phase 1 tests each evenly; Phase 2 (Thompson Sampling) spots winning banners (e.g. *illustrative Top-3:* `Ad 5`, `Ad 2`, `Ad 8`) and focuses **`85%` of spend** on them while leaving `15%` for backup exploration.
3. **Verified Result:** Across the `10k × 10` click dataset, Thompson Sampling converges around round `184` and achieves **`26.17%` CTR** (`2,617` clicks, `78` regret) vs. A/B's **`12.51%`** (`1,251` clicks, `1,444` regret).

---

## 📸 Live App Screenshots

| Live Ad Creative Optimizer (`/live-ad-feed`) | Top-1 Spotlight & Top-3 85% Promotion (`/live-ad-feed`) |
| :---: | :---: |
| ![Live Ad Feed CTR Rebalance](docs/screenshots/SS2_LiveAdFeed_CTR_Rebalance.png) | ![Top-1 Winner and Top-3 Promotion Board](docs/screenshots/SS4_Top1_Winner_And_Top3_Promotion.png) |

| Static RL vs. A/B Benchmark (`/optimization`) | Self-Optimizing Graph & Escalation (`/live-routing`) |
| :---: | :---: |
| ![Optimization RL vs AB Comparison](docs/screenshots/SS3_Optimization_RL_Benchmark.png) | ![Live Routing Auto-Escalation](docs/screenshots/SS1_LiveRouting_AutoEscalation.png) |

---

## 📈 Verified Benchmarks

### 1. Ad Selection Benchmark (`10,000 × 10` Click Dataset)
Source: [`experiments/datasets/advertisement_ctr_binary.csv`](experiments/datasets/advertisement_ctr_binary.csv) & [`bandit-algorithms.js`](frontend/src/lib/bandit-algorithms.js)

| Algorithm | Plain-English Idea | Measured CTR | Total Clicks | Regret (Missed Clicks) | Convergence Round |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Thompson Sampling** | Updates win probability curve every click; favors winners fast | **`26.17%`** | **`2,617`** | **`78`** | **Round `184`** (`+109.2%` vs A/B) |
| **UCB1** | Picks top performers plus an uncertainty bonus for under-tested ads | `21.78%` | `2,178` | `517` | Round `342` (`+74.1%`) |
| **Epsilon-Greedy (`ε=0.1`)** | Picks current best `90%` of the time; tests randomly `10%` | `20.37%` | `2,037` | `658` | Round `510` (`+62.8%`) |
| **Softmax** | Shares traffic proportionally based on average click rate | `16.66%` | `1,666` | `1,029` | Round `780` (`+33.2%`) |
| **Traditional A/B** | Splits traffic equally forever (`10%` each) | `12.51%` | `1,251` | `1,444` | Never adapts *(Baseline)* |

### 2. AI Inference Graph vs. Fixed Pipelines (`300` Mixed Queries, `$3.00` Cap)
Source: [`run_self_optimizing_graph_benchmark`](backend/app/ml/simulation.py)

| Strategy | Avg Quality | Avg Speed | Total Cost | Queries Completed | Budget Used | Reward Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `fixed_small_only` | `0.5802` | `120.0 ms` | `$0.3600` | `49.67%` | `12.0%` | `2.76` |
| `fixed_medium_rag` | `0.8359` | `600.0 ms` | `$1.4100` | `100.0%` | `47.0%` | `138.08` |
| `fixed_large_verified` | `0.4805` | `1282.35 ms` | `$2.9835` | `51.0%` | `99.45%` *(exhausted)* | `-61.15` |
| **`neuroroute_self_optimizing_graph`** | **`0.9034`** | `811.83 ms` | `$2.0318` | **`100.0%`** | `67.73%` | **`145.36 (+5.27% Lift)`** |

> Fixed large models burn the `$3.00` cap halfway through (`51%` completion). NeuroRoute finishes **`100%`** of queries at higher quality (`0.9034`), early-terminating **`94.33%`** of queries cleanly and escalating only **`5.67%`**.

---

## 🏗️ Architecture & Supabase Database

![Full-Stack System & Cloud Deployment Architecture](docs/architecture_system_stack.png)

### Tech Stack
* **Frontend:** Next.js 15, React 19, Tailwind CSS, Recharts, Lucide Icons
* **Backend:** Python, FastAPI, SQLAlchemy (`Decimal` monetary math), NumPy, Pandas, ReportLab (PDF), python-docx (Word)
* **Database & Auth:** Supabase PostgreSQL (18 RLS tables, 7 Realtime channels) with SQLite WAL local dev support

### Supabase Database Schema (`18` Org-Isolated Tables)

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

* **Tenant Isolation & Atomic Spend:** Row-Level Security (`is_org_member()`, `is_org_admin()`) isolates workspaces; `reserve_experiment_budget()` and `reserve_experiment_budget_multihop()` lock rows cleanly with `chk_budget_never_overspent` ([migrations](supabase/migrations/001_initial_schema.sql)).
* **Engineering Transparency:**
  * **Real & Persisted:** Online/static RL policies, safe AST/ROI tools, TF-cosine retrieval, guardrailed budget optimization, double-entry ledger locks, multi-tenant org isolation, `.pdf`/`.docx`/`.tsv` exports, and **17/17 passing backend tests**.
  * **Configurable Adapters:** `NEUROROUTE_PROVIDER_MODE=mock` provides repeatable demo execution by default without requiring paid LLM credits (`NEUROROUTE_PROVIDER_MODE=live` enables OpenAI/Gemini); Visual node planning models latency/cost scheduling; `Auto-Stream` / `Simulate Visitors` generate probabilistic test clicks alongside real user clicks.

---

## 🛠️ Run Locally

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

---

## 📁 Clean Repository Structure

```text
NeuroRoute/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # Auth, Experiments, Ad Showcase Upload, Live Inference, Budgets, Exports
│   │   ├── ml/              # Thompson Sampling, Contextual Bandits, UCB1, Graph Planner, Budget Optimizer, AST Tools
│   │   ├── services/        # Routing Orchestrator, Graph Executor, Budget Ledger, Rebalance, Auto-Stream
│   │   └── models/          # SQLAlchemy ORM models
│   └── tests/               # 17 end-to-end API, concurrency, graph & RL tests
├── frontend/src/
│   ├── app/                 # /live-ad-feed, /live-routing, /results, /optimization, /budget-management, /dashboard, /admin
│   └── lib/                 # API client, CSV parser, Realtime sync, client-side RL simulator
├── supabase/
│   ├── migrations/          # 001–003 PostgreSQL tables, RLS policies, atomic budget RPCs & Realtime
│   └── seed.sql             # Demo seed script
├── experiments/datasets/    # Built-in 10,000 × 10 binary CTR benchmark CSV
└── docs/                    # Architecture guides, PNG diagrams & UI screenshots
```
