<div align="center">

<h1>NeuroRoute × GROWKARO</h1>
<p><b>Self-Optimizing AI Inference Architecture, Live Ad Display, Dynamic Budget Optimization &amp; Automated Reporting</b></p>
<p><i>Stop sending simple queries to expensive AI pipelines — and stop wasting ad budget on losing creatives.</i></p>

<p>
  <a href="https://spectov-growkaro.vercel.app"><b>🌐 Live App (Vercel)</b></a> ·
  <a href="https://youtu.be/ifkpT6BM7SE?si=fpcVVv2yUo0J3Rxv"><b>🎥 Demo Video (YouTube)</b></a> ·
  <a href="docs/GROWKARO_NeuroRoute_Pitch_Deck.pptx"><b>📊 10-Slide Pitch PPT</b></a>
</p>
<p>
  <a href="#-the-problem--idea"><b>Problem &amp; Idea</b></a> ·
  <a href="#-how-live-ai-routing--ad-optimization-work"><b>Live Engine</b></a> ·
  <a href="#-platform-modules"><b>Modules</b></a> ·
  <a href="#-real-example-coca-cola-10-ad-campaign"><b>Coca-Cola Case Study</b></a> ·
  <a href="#-live-app-screenshots"><b>Screenshots</b></a> ·
  <a href="#-verified-benchmarks"><b>Benchmarks</b></a> ·
  <a href="#-architecture--supabase-database"><b>Architecture</b></a>
</p>

[![Pytest](https://img.shields.io/badge/Backend%20Tests-17%20Passed-10b981?style=for-the-badge)](backend/tests)
[![Next.js](https://img.shields.io/badge/Next.js%2015-14%20App%20Routes-25d6ff?style=for-the-badge)](frontend/src/app)
[![FastAPI](https://img.shields.io/badge/FastAPI-47%20API%20Endpoints-8b5cf6?style=for-the-badge)](backend/app/api/v1)
[![Supabase](https://img.shields.io/badge/Supabase-18%20RLS%20Tables%20%7C%207%20Realtime-74f7b6?style=for-the-badge)](supabase/migrations)
[![Graph Lift](https://img.shields.io/badge/AI%20Graph-94.33%25%20Early%20Stop%20%7C%20%2B5.27%25%20Reward-06b6d4?style=for-the-badge)](#-verified-benchmarks)
[![Ad Lift](https://img.shields.io/badge/Ad%20CTR%20Lift-%2B109.2%25%20vs%20A%2FB-f59e0b?style=for-the-badge)](#-verified-benchmarks)

</div>

<br>

![GROWKARO x NeuroRoute End-to-End Architecture](docs/architecture_live_ad_routing.png)

> **Creator & Author:** **Ayush Dhangar** (`SPECTOV_GROWKARO`)  
> **🌐 Live App (Vercel):** [`https://spectov-growkaro.vercel.app`](https://spectov-growkaro.vercel.app) &nbsp;|&nbsp; **🎥 YouTube Walkthrough:** [`https://youtu.be/ifkpT6BM7SE`](https://youtu.be/ifkpT6BM7SE?si=fpcVVv2yUo0J3Rxv) &nbsp;|&nbsp; **📊 Deck:** [`GROWKARO_NeuroRoute_Pitch_Deck.pptx`](docs/GROWKARO_NeuroRoute_Pitch_Deck.pptx)

---

## 💡 The Problem & Idea

### 1. Why Fixed AI Pipelines Waste Compute (**NeuroRoute**)
Sending *"What is HTTP status code 200?"* to a heavy reasoning + verification model is like calling a senior surgeon for a band-aid — while high-risk financial or visual prompts fail without knowledge retrieval, deterministic tools, or verification.
* **Our Solution:** **NeuroRoute (`/live-routing`)** combines **Contextual Reinforcement Learning (`LinUCB` & `Contextual Thompson Sampling`)** with a **6-stage dynamic computational graph**. For every incoming prompt, it estimates complexity and risk, constructs only the required DAG (`Small Model` at `~120 ms` → `TF-IDF RAG + Safe AST/ROI Tools + Medium Model` at `~600 ms` → `Vision + Reasoning + Verifier` at `~2.5 s`), checks confidence, and either **early-terminates** (`94.33%` of queries) or **auto-escalates** (`esc1` → `esc2`) inside strict atomic budget caps.

### 2. Why Online Ads Waste Money (**GrowKaro**)
Imagine launching **10 different banner ads** with **`$1,000`** using traditional Equal A/B Testing: all 10 ads keep receiving `10%` traffic even when 7 barely convert — stalling at **`12.51%` CTR** over `10,000` impressions.
* **Our Solution:** **GrowKaro** applies the exact same **Reinforcement Learning + Atomic Budget Kernel** to marketing. It plans copy and channels (`/ad-creation`, `/promoter-guide`), replays historical `{0, 1}` CTR sheets offline (`/results`, `/optimization`), serves winning live ad banners (`/live-ad-feed`), shifts spend automatically (`/budget-management`), and exports **`.pdf` / `.docx` / `.tsv`** reports.

---

## ⚡ Live System vs. Static System (At a Glance)

| Feature | **Live System (`/live-routing` & `/live-ad-feed`)** | **Static System (`/results`, `/optimization`, `/budget-management`)** |
| :--- | :--- | :--- |
| **When to use it** | Real-time AI queries or live website visitors arriving right now | Offline pre-campaign testing before spending live budget |
| **What you give it** | Send prompts with latency/risk/budget SLAs, or upload **5–10 ad images** | Upload a `{0, 1}` CSV/XLSX click sheet, enter manual rows, or replay `10,000 × 10` |
| **How AI decides** | **AI Queries:** `ComplexityEstimator` + Contextual Bandits + Confidence Escalation<br>**Live Ads:** Phase 1 fair A/B warmup → Phase 2 Thompson / UCB1 / LinUCB | Side-by-side replay across **Thompson Sampling, UCB1, ε-Greedy, Softmax, and A/B** |
| **What you get** | Dynamic graph trace, cost/latency telemetry, live winning banner, Top-1 Spotlight, Top-3 `85%` promote, PDF/Word/TSV reports | **GrowScore (`300–900`)**, regret curves, owner guidance, and `₹` / `$` budget splits |

---

## 🎯 How Live AI Routing & Ad Optimization Work

Both **Adaptive AI Routing (`/live-routing`)** and **Live Ad Display (`/live-ad-feed`)** run through the same orchestration pipeline (`handle_live_inference_request` in [`routing_service.py`](backend/app/services/routing_service.py), with serverless Vercel parity in [`standalone-backend.js`](frontend/src/lib/standalone-backend.js)).

### Live Execution Sequence

```mermaid
sequenceDiagram
    participant V as User / Live Visitor
    participant R as RL Orchestrator & Graph Planner
    participant B as Atomic BudgetLedger
    participant O as BudgetOptimizer + Recharts UI

    V->>R: Send AI Query or Request Next Ad Banner
    alt NeuroRoute AI Inference (/live-routing)
        R->>R: ComplexityEstimator + Contextual RL (LinUCB / CTS) -> Build Custom DAG
        R->>B: reserve_budget(init) -> Run Vision / RAG / AST Tool / Model / Verifier
        R->>R: ConfidenceCheck -> Early Stop (94.33%) or Atomic Escalation (esc1 -> esc2)
    else GrowKaro Live Ads (/live-ad-feed)
        R->>R: Phase 1 Fair A/B Warmup (obs % N) -> Phase 2 Thompson / UCB1 / LinUCB
        R->>B: reserve_budget() -> Display Winning Banner -> Click (+1) / Skip (0)
    end
    B-->>V: Settle Exact Decimal Cost & Return Output / Live Creative
    V->>O: Update Bandit Posterior -> Autonomous CTR Sweep & [5%..75%] Rebalance
```

### Key Capabilities Under the Hood

1. **Dynamic Computational Graph & Safe Tools ([`graph_planner.py`](backend/app/ml/graph_planner.py), [`graph_executor_service.py`](backend/app/services/graph_executor_service.py)):**
   * Routes queries across **4 tiered models (`Route A–D`)** plus conditional **Visual Encoder**, **TF-IDF Knowledge Retrieval (`RAG`)**, **Safe AST Math & ROI Calculator ([`tools.py`](backend/app/ml/tools.py))**, and **Cross-Verifier** (supporting optional `reference_answer` overlap scoring).
   * Multi-objective reward with quality gate ([`reward_model.py`](backend/app/ml/reward_model.py)) prevents fast broken outputs from earning positive scores.
2. **Live Website Ad Display & Autonomous Sweeps (`/live-ad-feed`, [`auto_stream_service.py`](backend/app/services/auto_stream_service.py)):**
   * Starts with unbiased round-robin A/B warmup, transitions automatically to live RL (**Thompson Sampling, UCB1, Contextual TS, LinUCB, ε-Greedy, Softmax**), spotlights the **Top-1 Winner**, promotes **Top 3 creatives (`85%` budget: `[40%, 27%, 18%]`)** in 1 click, and runs background CTR optimization sweeps.
3. **Atomic Budget Control & Rollbacks (`/budget-management`, [`budget_optimizer.py`](backend/app/ml/budget_optimizer.py), [`budget_service.py`](backend/app/services/budget_service.py)):**
   * Enforces total, daily, per-request, and per-route caps via `Decimal` (`NUMERIC(14, 6)`) double-entry **`BudgetLedger`** entries and idempotency keys.
   * Rebalances traffic smoothly inside **`[5% min floor .. 75% max cap]`** with `20%` step damping, exact `100.0000%` sums, manual overrides, and 1-click **version rollback**.
4. **Automated Reports & Pre-Campaign Studio (`/ad-creation`, `/promoter-guide`, [`experiments.py`](backend/app/api/v1/experiments.py)):**
   * Generates campaign copy briefs, compares **8 promotion channels** (`Google Search, Facebook, Instagram, TikTok, LinkedIn, Display, Native`), computes **GrowScore (`300–900`)**, and exports live audit reports in **`.pdf` (ReportLab)**, **`.docx` (python-docx)**, and **`.tsv`**.

---

## 🧩 Platform Modules

| Route | Module | What It Does |
| :--- | :--- | :--- |
| [`/live-routing`](frontend/src/app/live-routing/page.jsx) | **Adaptive AI Graph Router** | Run Easy, RAG+Tool, High-Risk Vision+Verifier, and Auto-Escalation demos with hop-by-hop traces, confidence gates, and circuit toggles. |
| [`/live-ad-feed`](frontend/src/app/live-ad-feed/page.jsx) | **Live Website Ad Optimizer** | Upload 5–10 banner images (or load 6 sample creatives), simulate visitors, spotlight #1 winner, promote Top 3 (`85%`), and export PDF/DOCX/TSV. |
| [`/budget-management`](frontend/src/app/budget-management/page.jsx) | **Budget & Atomic Ledger** | Dual static `₹`/`$` 6-mode planner + live atomic caps (`[5%..75%]`, `20%` damping), manual overrides, version rollback, and ledger history. |
| [`/results`](frontend/src/app/results/page.jsx) | **Dataset Lab & GrowScore** | Upload CSV/XLSX `{0, 1}` click sheets, replay the `10,000 × 10` dataset, score **GrowScore (`300–900`)**, and print PDF reports. |
| [`/optimization`](frontend/src/app/optimization/page.jsx) & `/experiments` | **RL & Graph Benchmark Lab** | 5-model RL vs. A/B comparison, animated RL learning simulator, 6-strategy routing benchmark, and graph vs. fixed pipeline benchmark. |
| [`/dashboard`](frontend/src/app/dashboard/page.jsx) & [`/analytics`](frontend/src/app/analytics/page.jsx) | **Command & Posterior Analytics** | Auto-stream controls, CTR sweep triggers, persisted `BanditState` posteriors, `OptimizationRun` rationales, and Supabase Realtime / SSE sync. |
| [`/ad-creation`](frontend/src/app/ad-creation/page.jsx) & [`/promoter-guide`](frontend/src/app/promoter-guide/page.jsx) | **Ad Studio & Channel Guide** | Structured campaign brief generator + 8-channel CTR/CPC benchmarks and industry playbooks. |
| [`/admin`](frontend/src/app/admin/page.jsx), `/login`, `/signup` | **Multi-Tenant Auth & Governance** | Org-isolated JWT auth, 1-click sandbox demo login, lifecycle controls (`start`/`pause`/`stop`), and immutable `audit_logs`. |

---

## 🥤 Real Example: Coca-Cola 10-Ad Campaign

Suppose **Coca-Cola** launches **10 creatives (`Ad 1`–`Ad 10`)** *(illustrative walkthrough applying the balanced 10k benchmark & live showcase workflow)*:

![Coca-Cola 10-Ad Optimization Case Study](docs/chart_cocacola_case_study.png)

1. **Equal A/B Wastes Spend:** Splitting `10%` each leaves 7 weak creatives burning `70%` of budget (`12.51%` baseline CTR).
2. **Fair Warmup → Smart Shift:** Phase 1 tests all 10 ads evenly, then Phase 2 (Thompson Sampling + Top-3 Promote) shifts **`85%` of budget** onto the Top 3 winners while keeping `15%` for exploration (`26.17%` balanced suite CTR, `78` regret).

---

## 📸 Live App Screenshots

| Self-Optimizing Graph & Escalation (`/live-routing`) | Live Ad Creative Optimizer (`/live-ad-feed`) |
| :---: | :---: |
| ![Live Routing Auto-Escalation](docs/screenshots/SS1_LiveRouting_AutoEscalation.png) | ![Live Ad Feed CTR Rebalance](docs/screenshots/SS2_LiveAdFeed_CTR_Rebalance.png) |

| Top-1 Spotlight & Top-3 85% Promotion (`/live-ad-feed`) | Static RL vs. A/B Benchmark (`/optimization`) |
| :---: | :---: |
| ![Top-1 Winner and Top-3 Promotion Board](docs/screenshots/SS4_Top1_Winner_And_Top3_Promotion.png) | ![Optimization RL vs AB Comparison](docs/screenshots/SS3_Optimization_RL_Benchmark.png) |

---

## 📈 Verified Benchmarks

Reproduce Suites 1–3 via [`run_benchmarks.py`](experiments/benchmarks/run_benchmarks.py) (`python experiments/benchmarks/run_benchmarks.py`), saved in [`latest_benchmark_results.json`](experiments/benchmarks/latest_benchmark_results.json).

### 1. Self-Optimizing Computational Graph vs. Fixed Pipelines (`300` Mixed Queries, `$3.00` Cap)
Source: [`run_self_optimizing_graph_benchmark`](backend/app/ml/simulation.py)

| Pipeline | Avg Quality | Avg Speed | Total Cost | Queries Completed | Budget Used | Reward Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `fixed_small_only` | `0.5802` | `120.0 ms` | `$0.3600` | `49.67%` | `12.0%` | `2.76` |
| `fixed_medium_rag` | `0.8359` | `600.0 ms` | `$1.4100` | `100.0%` | `47.0%` | `138.08` |
| `fixed_large_verified` | `0.4805` | `1282.35 ms` | `$2.9835` | `51.0%` | `99.45%` *(exhausted)* | `-61.15` |
| **`neuroroute_self_optimizing_graph`** | **`0.9034`** | `811.83 ms` | `$2.0318` | **`100.0%`** | `67.73%` | **`145.36 (+5.27% Lift)`** |

> Fixed large+verified models exhaust the `$3.00` cap at `51%` completion. **NeuroRoute** completes **`100%`** of queries at **`0.9034` quality**, early-terminating **`94.33%`** cleanly and escalating only **`5.67%`**.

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

### 3. Backend Historical Ad Replay (`advertisement_ctr_binary.csv`, `10,000 × 10` Matrix)
Source: [`latest_benchmark_results.json`](experiments/benchmarks/latest_benchmark_results.json) & [`advertisement_ctr_binary.csv`](experiments/datasets/advertisement_ctr_binary.csv) *(raw matrix where `Ad 10` has a `61.99%` CTR)*

| Policy | Execution Mode | Empirical CTR | Total Clicks | Pseudo-Regret | Best Arm | Convergence Round |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Thompson Sampling** | `historical_replay` | **`61.64%`** | **`6,164`** | **`35`** | `Ad 10` | Round `250` |
| **UCB1** | `historical_replay` | `61.24%` | `6,124` | `75` | `Ad 10` | Round `276` |
| **Softmax** | `historical_replay` | `59.09%` | `5,909` | `290` | `Ad 10` | Round `250` |
| **Epsilon-Greedy** | `historical_replay` | `57.39%` | `5,739` | `460` | `Ad 10` | Round `250` |
| **Random Baseline** | `historical_replay` | `18.17%` | `1,817` | `4,382` | `Ad 5` | — |
| **Fixed Route** | `historical_replay` | `17.03%` | `1,703` | `4,496` | `Ad 1` | Round `250` |

### 4. UI Default Balanced Ad Suite (`10,000 × 10` Preloaded Comparison View)
Source: [`bandit-algorithms.js`](frontend/src/lib/bandit-algorithms.js) *(balanced CTR baseline shown on `/optimization` prior to uploading a custom CSV or replaying `advertisement_ctr_binary.csv`)*

| Algorithm | Measured CTR | Total Clicks | Regret | Convergence & Lift vs. A/B |
| :--- | :---: | :---: | :---: | :--- |
| **Thompson Sampling** | **`26.17%`** | **`2,617`** | **`78`** | Round `184` (**`+109.2%`** extra clicks) |
| **UCB1** | `21.78%` | `2,178` | `517` | Round `342` (`+74.1%`) |
| **Epsilon-Greedy (`ε=0.1`)** | `20.37%` | `2,037` | `658` | Round `510` (`+62.8%`) |
| **Softmax** | `16.66%` | `1,666` | `1,029` | Round `780` (`+33.2%`) |
| **Traditional A/B** | `12.51%` | `1,251` | `1,444` | Never adapts *(Baseline)* |

---

## 🏗️ Architecture & Supabase Database

![Full-Stack System & Cloud Deployment Architecture](docs/architecture_system_stack.png)

### Tech Stack
* **Frontend (`14` App Routes):** Next.js 15, React 19, Tailwind CSS, Recharts, GSAP, Framer Motion, Lucide Icons
* **Backend (`47` HTTP Endpoints · `9` ML Modules · `12` Services):** Python, FastAPI, SQLAlchemy (`Decimal` monetary precision), NumPy, SciPy, Pandas, OpenPyXL, ReportLab (PDF), python-docx (Word), Matplotlib
* **Database, Auth & Realtime:** Supabase PostgreSQL (**18 RLS-isolated tables**, **7 Realtime publications**, atomic row-locking PL/pgSQL functions) + SQLite WAL local dev fallback
* **Security & Tests (`17/17` Passed):** Dual JWT auth (Supabase + HS256/`bcrypt`), server-side org isolation, SHA-256 prompt hashing (`hash_only`), sliding-window rate limiter, `3`-failure `30s` circuit breakers, verified in [`backend/tests`](backend/tests)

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

* **Provider & Deployment Modes:** Defaults to `NEUROROUTE_PROVIDER_MODE=mock` (`deterministic_mock`) for reproducible zero-cost demos (`live` enables OpenAI / Gemini); when `BACKEND_API_URL` is unset on Vercel, [`standalone-backend.js`](frontend/src/lib/standalone-backend.js) runs the RL, graph, ledger, and export runtime cleanly in browser `localStorage`.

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

### Run Tests
```bash
cd backend && pytest -q
```

---

## 📁 Repository Structure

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

Further docs: [`docs/architecture.md`](docs/architecture.md) · [`docs/api.md`](docs/api.md) · [`docs/ml.md`](docs/ml.md) · [`docs/database.md`](docs/database.md) · [`docs/security.md`](docs/security.md) · [`docs/deployment.md`](docs/deployment.md)
