<div align="center">

<h1>GROWKARO × NeuroRoute</h1>
<p><b>AI-Powered Ad Showcasing, Dynamic Budget Optimization, Automated Reporting &amp; Self-Optimizing AI Inference Routing</b></p>

<p>
  <a href="https://spectov-growkaro.vercel.app"><b>🌐 Live App</b></a> ·
  <a href="https://youtu.be/ifkpT6BM7SE?si=fpcVVv2yUo0J3Rxv"><b>🎥 2-Min Demo Video</b></a> ·
  <a href="docs/GROWKARO_NeuroRoute_Pitch_Deck.pptx"><b>📊 Pitch Deck (10 Slides)</b></a>
</p>
<p>
  <a href="#-what-is-growkaro"><b>What is GROWKARO</b></a> ·
  <a href="#-what-growkaro-does-ad-showcasing-budget-optimization--reports"><b>Ad &amp; Budget Suite</b></a> ·
  <a href="#-how-neuroroute-adaptive-ai-inference-is-implemented"><b>NeuroRoute Implementation</b></a> ·
  <a href="#-reinforcement-learning--optimization-architecture"><b>RL Techniques</b></a> ·
  <a href="#-measured-benchmarks"><b>Benchmarks</b></a> ·
  <a href="#-system-architecture--stack"><b>Architecture</b></a>
</p>

[![Live](https://img.shields.io/badge/Live%20Demo-Vercel-000000?style=for-the-badge&logo=vercel)](https://spectov-growkaro.vercel.app)
[![Tests](https://img.shields.io/badge/Backend%20Tests-17%2F17%20Passed-10b981?style=for-the-badge)](backend/tests)
[![Stack](https://img.shields.io/badge/Next.js%2015%20%2B%20FastAPI-47%20Endpoints-25d6ff?style=for-the-badge)](backend/app/api/v1)
[![Database](https://img.shields.io/badge/Supabase-18%20RLS%20Tables-74f7b6?style=for-the-badge)](supabase/migrations)

</div>

<br>

![GROWKARO x NeuroRoute End-to-End Architecture](docs/architecture_live_ad_routing.png)

> **Created by [Ayush Dhangar](https://github.com/AYUSHDHANGAR)** · **Live App:** [`spectov-growkaro.vercel.app`](https://spectov-growkaro.vercel.app) · **Demo Video:** [`youtu.be/ifkpT6BM7SE`](https://youtu.be/ifkpT6BM7SE?si=fpcVVv2yUo0J3Rxv)

---

## 🌱 What is GROWKARO?

**GROWKARO** is an end-to-end **AI marketing, live ad showcasing, and dynamic budget optimization platform** built to help businesses and growth teams launch better ads, stop burning money on underperforming creatives, and turn campaign data into clear, actionable reports.

Originally built around **Reinforcement Learning (Multi-Armed Bandits)** for advertisement selection and spend allocation, the platform extends that same adaptive decision and atomic budget engine into **NeuroRoute** — a **self-optimizing AI computational graph router** that dynamically decides the cheapest, fastest, and safest AI execution path for every incoming request.

---

## 📢 What GROWKARO Does: Ad Showcasing, Budget Optimization & Reports

### 1. Ad Creation & Channel Intelligence (`/ad-creation`, `/promoter-guide`)
* **Ad Creation Studio ([`/ad-creation`](frontend/src/app/ad-creation/page.jsx)):** Generates structured campaign briefs—headlines, primary copy, CTAs, creative direction, and 2-hook A/B test plans—tailored to business category (*Loan & Finance, Food, Local Service, Fashion & Beauty, Education, Travel*), channel, and goal.
* **8-Channel Promoter Guide ([`/promoter-guide`](frontend/src/app/promoter-guide/page.jsx)):** Compares **8 promotion platforms** (*Google Search, Facebook, Instagram, Google Display, Food Blogs/Native, TikTok, LinkedIn*) using CTR benchmarks (`0.27%`–`6.66%`) and CPC/CPM/CPL cost efficiency ([`ad-platforms.js`](frontend/src/lib/ad-platforms.js)).

### 2. Live Ad Showcasing & Real-Time CTR Optimization (`/live-ad-feed`)
* **Multi-Banner Showcase:** Upload **5–10 real banner creatives** (or launch **6 built-in sample banners**) directly onto a live simulated publisher feed ([`routes.py`](backend/app/api/v1/routes.py), [`page.jsx`](frontend/src/app/live-ad-feed/page.jsx)).
* **Fair Cold-Start → Live Bandit Takeover:** Starts with unbiased round-robin A/B testing (`initial_ab_testing`) so no creative is starved early, then automatically transitions (`rl_live_optimization`) to **Thompson Sampling, UCB1, Contextual Thompson, LinUCB, ε-Greedy, or Softmax** across 4 visitor segments.
* **Top-1 Winner & Top-3 Promotion:** Real clicks (`+1`) and skips (`0`) update posteriors live, spotlight the **#1 Winning Creative**, trigger autonomous CTR optimization sweeps ([`auto_stream_service.py`](backend/app/services/auto_stream_service.py)), and let teams click **`Auto-Promote Top 3 (85% Budget)`** (`[40%, 27%, 18%]` + `15%` exploration reserve).

### 3. Dynamic Budget Optimization & Zero-Overspend Ledger (`/budget-management`)
* **Static Campaign Budget Planner (`₹` INR / `$` USD):** Splits any campaign budget across 6 allocation modes (`rank_weighted`, `thompson_sampling`, `ucb`, `epsilon_greedy`, `softmax`, `traditional_ab`) in [`dataset_service.py`](backend/app/services/dataset_service.py).
* **Live Atomic Budget Controller:** Enforces `total_budget`, `daily_budget`, `per_request_cost_limit`, and `per_route_caps` using `Decimal` (`NUMERIC(14, 6)`) double-entry **`BudgetLedger`** reservations (`reserve_budget()` → `settle_budget()`), `[5%..75%]` concentration bounds, `20%` step damping, manual overrides, and **1-click version rollback** ([`budget_optimizer.py`](backend/app/ml/budget_optimizer.py), [`budget_service.py`](backend/app/services/budget_service.py)).

### 4. Offline Dataset Replay, GrowScore & Report Creation (`/results`, `/optimization`)
* **CSV/XLSX Diagnostics & GrowScore (`300–900`):** Validates binary `{0, 1}` click sheets, supports manual ad entry or 1-click **`10,000 × 10` dataset replay**, translates CTR/confidence into plain-English **GrowScore (`300–900`)** recommendations, and compares 5 RL algorithms against Equal A/B testing.
* **Automated Export Reports:** Generates downloadable **`.pdf` (ReportLab)**, **`.docx` (python-docx)** (with Top-3 promotion tables and CTR sweep history), and **`.tsv`** impression-level audit files ([`experiments.py`](backend/app/api/v1/experiments.py#L480-L678)), plus printable browser summaries ([`report.js`](frontend/src/lib/report.js)).

<table>
  <tr>
    <td width="50%">
      <img src="docs/screenshots/SS2_LiveAdFeed_CTR_Rebalance.png" alt="Live Ad Feed & CTR Optimization" />
      <p align="center"><b>Live Ad Showcasing (<code>/live-ad-feed</code>)</b><br><sub>Dynamic banner selection, visitor click feedback & automated CTR sweeps.</sub></p>
    </td>
    <td width="50%">
      <img src="docs/screenshots/SS4_Top1_Winner_And_Top3_Promotion.png" alt="Top-1 Winner & Top-3 Promotion" />
      <p align="center"><b>Top-1 Spotlight &amp; Top-3 85% Promotion</b><br><sub>Concentrates budget on the top 3 ads while keeping 15% exploration.</sub></p>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="docs/screenshots/SS3_Optimization_RL_Benchmark.png" alt="RL vs A/B Benchmark" />
      <p align="center"><b>Offline RL Replay (<code>/optimization</code>)</b><br><sub>Thompson Sampling, UCB1, ε-Greedy &amp; Softmax vs. static A/B testing.</sub></p>
    </td>
    <td width="50%">
      <img src="docs/chart_cocacola_case_study.png" alt="Coca-Cola 10-Ad Case Study" />
      <p align="center"><b>Coca-Cola 10-Ad Campaign Walkthrough</b><br><sub>Phase 1 equal test → Phase 2 Thompson Sampling shifting 85% to Top 3.</sub></p>
    </td>
  </tr>
</table>

---

## 🧠 How NeuroRoute Adaptive AI Inference Is Implemented

Inside the same platform (`/live-routing`), **NeuroRoute** applies our adaptive routing and atomic budget architecture to **AI inference execution**—replacing static single-model pipelines with a **6-stage dynamic computational graph** ([`graph_planner.py`](backend/app/ml/graph_planner.py), [`graph_executor_service.py`](backend/app/services/graph_executor_service.py)):

```mermaid
flowchart LR
    A[Incoming Prompt + Context] --> B[1. ComplexityEstimator]
    B -->|Score, Risk, Modalities & Budget Cap| C[2. ComputationalGraphPlanner + Contextual RL]
    C -->|Easy < 0.35| D1[Route A: Small Model ~120 ms]
    C -->|Moderate < 0.70| D2[TF-IDF RAG + Safe AST/ROI Tool + Route B ~600 ms]
    C -->|High-Risk / Visual >= 0.70| D3[Visual Encoder + RAG + Tool + Route C + Verifier ~2.5 s]
    D1 --> E[3. Atomic Budget Reserve & Execute]
    D2 --> E
    D3 --> E
    E --> F{4. ConfidenceCheck}
    F -->|confidence >= threshold: 94.33%| G[Early Termination]
    F -->|confidence < threshold: 5.67%| H[Atomic Hop Reserve esc1/esc2 & Escalate Tier]
    H --> F
```

### How Each Stage Maps to Our Codebase

* **Complexity & Risk Estimation ([`ComplexityEstimator`](backend/app/ml/graph_planner.py#L76-L170)):** Evaluates prompt difficulty, domain risk (`finance`, `medical`, `legal`, `security`, `compliance`, `math`), visual modality requests (`vision` / `image`), knowledge retrieval cues (`needs_retrieval`), and arithmetic/ROI patterns (`needs_tool`), assigning a per-query budget slice (`$0.005` easy, `$0.025` moderate, `$0.08` high-risk).
* **Dynamic Model, RAG, Vision, Tool & Verifier Graph ([`ComputationalGraphPlanner`](backend/app/ml/graph_planner.py#L173-L300)):** Dynamically wires only the required nodes for that input:
  * **4 Model Tiers (`Route A–D`):** Fast Small (`route-a-small`), RAG-Grounded Medium (`route-b-rag`), Deep Reasoning (`route-c-reasoning`), and Cross-Verified (`route-d-verified`).
  * **Conditional Components:** **Visual Encoder** (`VisualProcessor`), **TF-IDF Cosine Knowledge Retriever** (`retrieve_rag_context` in [`inference_service.py`](backend/app/services/inference_service.py)), **Safe AST Math & ROI Calculator** ([`tools.py`](backend/app/ml/tools.py) — zero `eval()`), and **Cross-Verifier** (`VerifierModel` + optional `reference_answer` overlap check).
* **Confidence Estimation & Auto-Escalation ([`estimate_execution_confidence`](backend/app/ml/graph_planner.py#L303-L336)):** Scores output confidence (`0.05–0.99`) across model-complexity alignment, RAG grounding, tool execution, and verifier checks. Queries meeting the threshold **stop early** (`94.33%` of benchmark runs); low-confidence runs atomically reserve incremental budget (`esc1` → `esc2`) and escalate up the model hierarchy (`small → medium → reasoning → verifier`) until satisfied or capped.
* **Cost/Latency Tracking & Circuit Breakers:** Every hop settles exact `Decimal` token costs, records latency & execution traces in `graph_execution_traces`, and opens a `30s` circuit breaker after `3` consecutive provider failures.

<p align="center">
  <img src="docs/screenshots/SS1_LiveRouting_AutoEscalation.png" alt="NeuroRoute Live Computational Graph & Auto-Escalation UI" width="85%" />
  <br><sub><b>Live AI Computational Graph Console (<code>/live-routing</code>):</b> Per-hop execution trace, quality gate reward, confidence check &amp; automatic escalation.</sub>
</p>

---

## 🔬 Reinforcement Learning & Optimization Architecture

Both **GrowKaro Ad Selection** and **NeuroRoute Model Routing** run on a unified online learning and budget optimization core:

### 1. Multi-Armed & Contextual Bandit Suite (`backend/app/ml/`)
* **Thompson Sampling ([`thompson_sampling.py`](backend/app/ml/thompson_sampling.py)):** Maintains conjugate `Beta(α, β)` posteriors for binary CTR (`{0, 1}`) and Normal-Inverse-Gamma (`GaussianArmPosterior`) posteriors for continuous multi-objective rewards.
* **Contextual Bandits — LinUCB & Contextual Thompson Sampling ([`contextual_bandit.py`](backend/app/ml/contextual_bandit.py)):** Projects incoming queries and visitor segments into a normalized **10-D feature vector** (`bias`, `query_length_norm`, `complexity_estimate`, `requires_retrieval`, `requires_tool`, `reasoning_difficulty`, `latency_urgency`, `budget_headroom`, `domain_fit`, `availability_ratio`), updating per-route ridge matrices (`A`, `b` and `B`, `f`) online.
* **UCB1, ε-Greedy & Softmax ([`ucb.py`](backend/app/ml/ucb.py), [`simulation.py`](backend/app/ml/simulation.py)):** Deterministic upper-confidence exploration (`mean + sqrt(1.5·ln(t)/n)`), `10%` ε-exploration, and Boltzmann temperature scaling ($\tau = 0.15$).

### 2. Quality-Gated Multi-Objective Reward ([`reward_model.py`](backend/app/ml/reward_model.py))

$$R = w_q \cdot \text{Quality} - w_l \cdot \frac{\text{Latency}}{L_{\max}} - w_c \cdot \frac{\text{Cost}}{C_{\max}} - w_f \cdot \mathbb{1}_{\text{fail}}$$

If `Quality < quality_threshold` or execution fails, a safety penalty clamps reward strictly negative so cheap, broken responses can never hijack the bandit.

### 3. Guardrailed Budget Allocation ([`budget_optimizer.py`](backend/app/ml/budget_optimizer.py))
Separates **reward estimation** (`BanditState`) from **traffic/spend shifting** (`BudgetAllocationOptimizer`) using cost-aware softmax scoring, water-filling simplex projection onto `[5% floor .. 75% cap]`, `20%` max step damping per checkpoint, and exact `Decimal("100.0000")` normalization.

---

## 📈 Measured Benchmarks

Reproducible via [`run_benchmarks.py`](experiments/benchmarks/run_benchmarks.py) ([`latest_benchmark_results.json`](experiments/benchmarks/latest_benchmark_results.json)).

### 1. Self-Optimizing Computational Graph vs. Fixed Pipelines (`300` Mixed Queries, `$3.00` Cap)

| Pipeline | Avg Quality | Avg Speed | Total Cost | Completed | Budget Used | Reward Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `fixed_small_only` | `0.5802` | `120.0 ms` | `$0.3600` | `49.67%` | `12.0%` | `2.76` |
| `fixed_medium_rag` | `0.8359` | `600.0 ms` | `$1.4100` | `100.0%` | `47.0%` | `138.08` |
| `fixed_large_verified` | `0.4805` | `1282.35 ms` | `$2.9835` | `51.0%` | `99.45%` *(exhausted)* | `-61.15` |
| **`neuroroute_self_optimizing_graph`** | **`0.9034`** | `811.83 ms` | `$2.0318` | **`100.0%`** | `67.73%` | **`145.36 (+5.27% Lift)`** |

> Fixed large+verified models exhaust the `$3.00` cap halfway through (`51%`). **NeuroRoute** completes **`100%`** of queries at higher quality (`0.9034`), early-terminating **`94.33%`** cleanly and escalating only **`5.67%`**.

### 2. Historical Ad CTR Replay (`10,000 × 10` Matrix — [`advertisement_ctr_binary.csv`](experiments/datasets/advertisement_ctr_binary.csv))

| Policy | Empirical CTR | Total Clicks | Pseudo-Regret | Best Arm | Convergence |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Thompson Sampling** | **`61.64%`** | **`6,164`** | **`35`** | `Ad 10` | Round `250` |
| **UCB1** | `61.24%` | `6,124` | `75` | `Ad 10` | Round `276` |
| **Softmax** | `59.09%` | `5,909` | `290` | `Ad 10` | Round `250` |
| **Epsilon-Greedy** | `57.39%` | `5,739` | `460` | `Ad 10` | Round `250` |
| **Random / Fixed Baseline** | `18.17%` / `17.03%` | `1,817` / `1,703` | `4,382` / `4,496` | `Ad 5` / `Ad 1` | — |

<details>
<summary><b>📊 Expand Additional Benchmarks: 6-Strategy AI Inference Routing (`400` Queries) & Balanced UI Ad Suite (`+109.2%` Lift)</b></summary>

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

## 🧩 System Architecture & Stack

![Full-Stack System & Cloud Deployment Architecture](docs/architecture_system_stack.png)

* **Frontend (`14` App Routes):** Next.js 15, React 19, Tailwind CSS, Recharts, GSAP, Framer Motion, Lucide Icons (`/live-ad-feed`, `/live-routing`, `/budget-management`, `/results`, `/optimization`, `/dashboard`, `/analytics`, `/ad-creation`, `/promoter-guide`, `/admin`)
* **Backend (`47` HTTP Endpoints · `9` ML Modules · `12` Services):** Python, FastAPI, SQLAlchemy (`Decimal`), NumPy, SciPy, Pandas, OpenPyXL, ReportLab (PDF), python-docx (Word)
* **Database & Security:** Supabase PostgreSQL (**18 RLS-isolated tables**, **7 Realtime channels**, atomic row-locking PL/pgSQL RPCs) + SQLite WAL dev fallback; dual JWT auth (Supabase + HS256/`bcrypt`), SHA-256 prompt hashing, sliding-window rate limiter, and `17/17` passing automated `pytest` tests
* **Deployment & Provider Modes:** Configurable between `NEUROROUTE_PROVIDER_MODE=mock` (deterministic zero-cost demos) and `live` (OpenAI / Gemini); Vercel includes a serverless browser runtime ([`standalone-backend.js`](frontend/src/lib/standalone-backend.js)) when `BACKEND_API_URL` is unset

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
# Option 1: Docker Compose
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
