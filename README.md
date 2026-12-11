<div align="center">

<h1>NeuroRoute × GROWKARO</h1>
<p><b>Self-Optimizing AI Inference Routing, Adaptive Ad Display &amp; Atomic Budget Control</b></p>
<p><i>Stop running every prompt through your largest LLM — and stop burning ad spend on losing creatives.</i></p>

<p>
  <a href="https://spectov-growkaro.vercel.app"><b>🌐 Live App</b></a> ·
  <a href="https://youtu.be/ifkpT6BM7SE?si=fpcVVv2yUo0J3Rxv"><b>🎥 2-Min Demo Video</b></a> ·
  <a href="docs/GROWKARO_NeuroRoute_Pitch_Deck.pptx"><b>📊 Pitch Deck (10 Slides)</b></a> ·
  <a href="#-product-walkthrough"><b>📸 UI Walkthrough</b></a> ·
  <a href="#-measured-results"><b>📈 Benchmarks</b></a>
</p>

[![Live](https://img.shields.io/badge/Live%20Demo-Vercel-000000?style=for-the-badge&logo=vercel)](https://spectov-growkaro.vercel.app)
[![Tests](https://img.shields.io/badge/Backend%20Tests-17%2F17%20Passed-10b981?style=for-the-badge)](backend/tests)
[![Stack](https://img.shields.io/badge/Next.js%2015%20%2B%20FastAPI-47%20Endpoints-25d6ff?style=for-the-badge)](backend/app/api/v1)
[![Database](https://img.shields.io/badge/Supabase-18%20RLS%20Tables-74f7b6?style=for-the-badge)](supabase/migrations)

</div>

<br>

![GROWKARO x NeuroRoute End-to-End Architecture](docs/architecture_live_ad_routing.png)

> **Built by [Ayush Dhangar](https://github.com/AYUSHDHANGAR)** · **Live App:** [`spectov-growkaro.vercel.app`](https://spectov-growkaro.vercel.app) · **Demo Video:** [`youtu.be/ifkpT6BM7SE`](https://youtu.be/ifkpT6BM7SE?si=fpcVVv2yUo0J3Rxv)

---

## ⚡ At a Glance: Impact & Why It Matters

| Key Metric | Measured Outcome | Baseline Comparison |
| :--- | :---: | :--- |
| **AI Inference Graph Completion** | **`100%` of 300 queries** | Fixed large+verified model exhausts `$3.00` cap at **`51%`** |
| **AI Quality & Compute Savings** | **`0.9034` avg quality · `94.33%` early stop** | **`+5.27%` reward lift** over best fixed pipeline (`medium+rag`) |
| **Ad Selection Lift (Thompson RL)** | **`61.64%` CSV replay · `26.17%` balanced suite** | **`+109.2%` extra clicks** vs. static Equal A/B (`12.51%`) |
| **Monetary Safety** | **`0` overspends** | `Decimal` double-entry ledger + row-level DB locks |

### The Shift: Before vs. After

| Domain | Traditional Static Pipeline | **NeuroRoute × GROWKARO** |
| :--- | :--- | :--- |
| **AI Inference** | Every query hits the same expensive model (`Input → Large LLM → Output`), wasting latency on simple lookups and under-checking risky tasks. | **6-stage dynamic graph:** estimates complexity & risk, attaches only required **Vision / TF-IDF RAG / Safe AST Tools / Verifier**, checks confidence, and **escalates only when needed**. |
| **Ad Spend & Budgets** | Equal A/B testing locks `10%` traffic onto every ad from start to finish, burning `70%` of budget on weak creatives. | **Phase 1 fair warmup → Phase 2 Bandit RL** (`Thompson`, `UCB1`, `Contextual TS`, `LinUCB`) shifts traffic automatically, promotes **Top 3 (`85%`)**, and exports **PDF / DOCX / TSV** reports. |

---

## 🧠 How the Adaptive Engine Works

Both **Adaptive AI Routing (`/live-routing`)** and **Live Website Ad Display (`/live-ad-feed`)** share one real-time orchestration core ([`routing_service.py`](backend/app/services/routing_service.py), with zero-setup Vercel runtime parity in [`standalone-backend.js`](frontend/src/lib/standalone-backend.js)):

```mermaid
sequenceDiagram
    participant U as User / Live Visitor
    participant G as Graph Planner & Bandit RL
    participant L as Atomic BudgetLedger (Decimal)
    participant O as Guardrailed Optimizer

    U->>G: Send AI Prompt or Request Ad Banner
    alt Adaptive AI Inference (/live-routing)
        G->>G: ComplexityEstimator + LinUCB/CTS -> Build Custom DAG
        G->>L: reserve_budget(init) -> Run Vision / RAG / AST Tool / Route A–D
        G->>G: ConfidenceCheck -> Early Stop (94.33%) or Escalate (esc1 -> esc2)
    else Live Ad Optimization (/live-ad-feed)
        G->>G: Phase 1 Fair A/B Warmup -> Phase 2 Thompson / UCB1 / LinUCB
        G->>L: reserve_budget() -> Display Winning Creative -> Click (+1) / Skip (0)
    end
    L-->>U: Settle Exact Cost & Serve Output / Live Creative
    U->>O: Update Beta / Ridge Posteriors & Rebalance Inside [5%..75%] Bounds
```

### Core Capabilities

* **Dynamic Computational Graph (`/live-routing`):** Routes easy queries directly to a fast small model (`~120 ms`), moderate queries through TF-IDF RAG + safe AST math/ROI tools + medium model (`~600 ms`), and high-risk or visual queries through Vision + RAG + Reasoning + Verifier (`~2.5 s`) with confidence-gated auto-escalation ([`graph_planner.py`](backend/app/ml/graph_planner.py), [`tools.py`](backend/app/ml/tools.py)).
* **Live Ad Optimization & Promotion (`/live-ad-feed`):** Upload **5–10 ad banners** (or load 6 built-in creatives), run unbiased Phase 1 A/B warmup → Phase 2 RL across 4 visitor segments, spotlight the **#1 Winner**, and trigger 1-click **`Auto-Promote Top 3 (85% Budget)`** (`[40%, 27%, 18%]`).
* **Offline Lab & GrowScore (`/results`, `/optimization`):** Validate `{0, 1}` CSV/XLSX logs, replay `10,000 × 10` historical campaigns, inspect **GrowScore (`300–900`)** owner recommendations, and simulate 5 RL models side-by-side.
* **Guardrailed Budget Engine & Exports (`/budget-management`):** Enforces `Decimal` (`NUMERIC(14, 6)`) total, daily, and per-route caps with `[5%..75%]` bounds, `20%` step damping, **version rollback**, static `₹`/`$` 6-mode splits, and **`.pdf` / `.docx` / `.tsv`** audit report downloads.

---

## 📸 Product Walkthrough

<table>
  <tr>
    <td width="50%">
      <img src="docs/screenshots/SS1_LiveRouting_AutoEscalation.png" alt="Live AI Computational Graph & Auto-Escalation" />
      <p align="center"><b>1. Adaptive AI Graph (<code>/live-routing</code>)</b><br><sub>Dynamic DAG execution with Complexity Estimator, Confidence Gate & atomic multi-hop escalation.</sub></p>
    </td>
    <td width="50%">
      <img src="docs/screenshots/SS2_LiveAdFeed_CTR_Rebalance.png" alt="Live Ad Display & CTR Rebalance" />
      <p align="center"><b>2. Live Ad Display & CTR Engine (<code>/live-ad-feed</code>)</b><br><sub>Real-time creative ranking, visitor click feedback & automated CTR sweeps.</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="docs/screenshots/SS4_Top1_Winner_And_Top3_Promotion.png" alt="Top-1 Winner Spotlight & Top-3 Promotion" />
      <p align="center"><b>3. Top-1 Spotlight & Top-3 85% Promotion</b><br><sub>Concentrates spend on winning banners while preserving a 15% exploration floor.</sub></p>
    </td>
    <td width="50%">
      <img src="docs/screenshots/SS3_Optimization_RL_Benchmark.png" alt="Multi-Model RL vs A/B Benchmark" />
      <p align="center"><b>4. Multi-Model RL Lab (<code>/optimization</code>)</b><br><sub>Side-by-side Thompson Sampling, UCB1, ε-Greedy & Softmax vs. Equal A/B testing.</sub></p>
    </td>
  </tr>
</table>

### 🥤 Case Study: Coca-Cola 10-Ad Campaign
When **10 creatives (`Ad 1`–`Ad 10`)** compete for budget, equal A/B burns `70%` of impressions on underperformers (`12.51%` CTR). Moving from Phase 1 warmup into **Thompson Sampling + Top-3 85% promotion** concentrates spend on winning creatives (`26.17%` balanced suite CTR, `78` regret vs. `1,444`).

![Coca-Cola 10-Ad Optimization Case Study](docs/chart_cocacola_case_study.png)

---

## 📈 Measured Results

All benchmarks are reproducible via [`run_benchmarks.py`](experiments/benchmarks/run_benchmarks.py) ([`latest_benchmark_results.json`](experiments/benchmarks/latest_benchmark_results.json)).

### 1. Self-Optimizing Computational Graph vs. Fixed Pipelines (`300` Mixed Queries, `$3.00` Cap)

| Pipeline | Avg Quality | Avg Speed | Total Cost | Completed | Budget Used | Reward Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `fixed_small_only` | `0.5802` | `120.0 ms` | `$0.3600` | `49.67%` | `12.0%` | `2.76` |
| `fixed_medium_rag` | `0.8359` | `600.0 ms` | `$1.4100` | `100.0%` | `47.0%` | `138.08` |
| `fixed_large_verified` | `0.4805` | `1282.35 ms` | `$2.9835` | `51.0%` | `99.45%` *(exhausted)* | `-61.15` |
| **`neuroroute_self_optimizing_graph`** | **`0.9034`** | `811.83 ms` | `$2.0318` | **`100.0%`** | `67.73%` | **`145.36 (+5.27% Lift)`** |

### 2. Historical Ad CTR Replay (`10,000 × 10` Matrix — [`advertisement_ctr_binary.csv`](experiments/datasets/advertisement_ctr_binary.csv))

| Policy | Empirical CTR | Total Clicks | Pseudo-Regret | Best Arm | Convergence |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Thompson Sampling** | **`61.64%`** | **`6,164`** | **`35`** | `Ad 10` | Round `250` |
| **UCB1** | `61.24%` | `6,124` | `75` | `Ad 10` | Round `276` |
| **Softmax** | `59.09%` | `5,909` | `290` | `Ad 10` | Round `250` |
| **Epsilon-Greedy** | `57.39%` | `5,739` | `460` | `Ad 10` | Round `250` |
| **Random / Fixed Baseline** | `18.17%` / `17.03%` | `1,817` / `1,703` | `4,382` / `4,496` | `Ad 5` / `Ad 1` | — |

<details>
<summary><b>📊 Expand Additional Suites: 6-Strategy AI Routing (`400` Queries) & Balanced UI Ad Suite (`+109.2%` Lift)</b></summary>

#### 6-Strategy AI Inference Routing (`400` Queries, `$5.00` Cap)
| Strategy | Avg Quality | Avg Latency | Total Cost | Success Rate | Cumulative Reward | Regret |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `rule_based` | `0.8724` | `1073.59 ms` | `$3.0678` | `100.0%` | `181.01` | `3.28` |
| **`linucb` (Contextual RL)** | **`0.8675`** | `1295.92 ms` | `$3.8061` | **`99.75%`** | **`172.33`** | `11.89` |
| `fixed_rag` | `0.7690` | `762.06 ms` | `$1.8000` | `100.0%` | `165.92` | `18.20` |
| `contextual_thompson_sampling` | `0.8552` | `1438.61 ms` | `$4.3395` | `99.75%` | `164.99` | `19.24` |
| `always_large` | `0.8554` | `1654.47 ms` | `$4.8000` | `100.0%` | `161.27` | `23.02` |
| `random_routing` | `0.7751` | `1235.61 ms` | `$3.7086` | `92.5%` | `130.92` | `53.20` |
| `always_small` | `0.5411` | `280.76 ms` | `$0.4800` | `74.0%` | `44.98` | `139.05` |

#### Preloaded UI Balanced Ad Suite (`10,000 × 10` Default Comparison View in [`bandit-algorithms.js`](frontend/src/lib/bandit-algorithms.js))
| Algorithm | Measured CTR | Total Clicks | Regret | Lift vs. Equal A/B |
| :--- | :---: | :---: | :---: | :--- |
| **Thompson Sampling** | **`26.17%`** | **`2,617`** | **`78`** | **`+109.2%`** (Round `184`) |
| **UCB1** | `21.78%` | `2,178` | `517` | `+74.1%` (Round `342`) |
| **Epsilon-Greedy (`ε=0.1`)** | `20.37%` | `2,037` | `658` | `+62.8%` (Round `510`) |
| **Softmax** | `16.66%` | `1,666` | `1,029` | `+33.2%` (Round `780`) |
| **Traditional A/B** | `12.51%` | `1,251` | `1,444` | Baseline |

</details>

---

## 🧩 Architecture & Stack

![Full-Stack System & Cloud Deployment Architecture](docs/architecture_system_stack.png)

* **Frontend (`14` App Routes):** Next.js 15, React 19, Tailwind CSS, Recharts, GSAP, Framer Motion, Lucide Icons — including `/live-routing`, `/live-ad-feed`, `/budget-management`, `/results`, `/optimization`, `/dashboard`, `/analytics`, `/ad-creation`, `/promoter-guide`, `/admin`
* **Backend (`47` HTTP Endpoints · `9` ML Modules · `12` Services):** FastAPI, SQLAlchemy (`Decimal`), NumPy, SciPy, Pandas, OpenPyXL, ReportLab (PDF), python-docx (Word)
* **Database & Security:** Supabase PostgreSQL (**18 RLS-isolated tables**, **7 Realtime channels**, atomic row-locking PL/pgSQL functions) + SQLite WAL local dev fallback; dual JWT auth, SHA-256 prompt hashing, sliding-window rate limiting, and `3`-failure `30s` circuit breakers
* **Provider & Serverless Modes:** Runs deterministically with `NEUROROUTE_PROVIDER_MODE=mock` by default (switch to `live` for OpenAI/Gemini), and mirrors the runtime in [`standalone-backend.js`](frontend/src/lib/standalone-backend.js) when deployed on Vercel without an external API server

<details>
<summary><b>🗄️ Expand 18-Table Multi-Tenant PostgreSQL ER Diagram & Repo Map</b></summary>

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

```text
NeuroRoute/
├── backend/
│   ├── app/api/v1/          # 47 HTTP routes (Auth, Experiments, Ad Showcase, Inference, Budgets, Exports)
│   ├── app/ml/              # Thompson, LinUCB, Contextual TS, UCB1, Graph Planner, Budget Optimizer, AST Tools
│   ├── app/services/        # Routing, Graph Executor, Inference/RAG, Budget Ledger, Allocation, Auto-Stream
│   └── tests/               # 17 Pytest checks (E2E API, Budget Concurrency, Graph Routing, ML Algorithms)
├── frontend/src/
│   ├── app/                 # 14 Next.js App Router pages + API/upload handlers
│   └── lib/                 # API client, CSV parser, Realtime sync, PDF report, Standalone Runtime
├── supabase/migrations/     # 001–004 PostgreSQL 18 tables, RLS policies, atomic RPCs & Realtime
├── experiments/             # 10,000 × 10 CTR benchmark CSV & reproducible benchmark suite
└── docs/                    # Architecture diagrams, pitch deck, screenshots & technical guides
```

</details>

---

## 🚀 Quick Start

Copy [`.env.example`](.env.example) to `backend/.env` and [`frontend/.env.example`](frontend/.env.example) to `frontend/.env.local`.

```bash
# Option 1: Full stack via Docker Compose
docker compose up --build -d

# Option 2: Run locally
cd backend && pip install -r requirements.txt && uvicorn app.main:app --port 8000 --reload
cd frontend && npm install && npm run dev

# Run backend verification suite (17/17 tests)
cd backend && pytest -q
```

---

<div align="center">
  <sub>Further documentation: <a href="docs/architecture.md">Architecture</a> · <a href="docs/api.md">API</a> · <a href="docs/ml.md">ML Algorithms</a> · <a href="docs/database.md">Database</a> · <a href="docs/security.md">Security</a> · <a href="docs/deployment.md">Deployment</a></sub>
</div>
