<div align="center">

<h1>GROWKARO × NeuroRoute</h1>
<p><b>AI-Powered Ad Creation, Live Ad Showcasing, Reinforcement Learning Budget Optimization &amp; Self-Optimizing AI Inference Routing</b></p>
<p><i>Stop wasting ad spend on underperforming creatives — and stop running simple AI queries through expensive model pipelines.</i></p>

<p>
  <a href="https://spectov-growkaro.vercel.app"><b>🌐 Live App (Vercel)</b></a> ·
  <a href="https://youtu.be/ifkpT6BM7SE?si=fpcVVv2yUo0J3Rxv"><b>🎥 5-Min Demo Video</b></a> ·
  <a href="docs/GROWKARO_NeuroRoute_Pitch_Deck.pptx"><b>📊 10-Slide Pitch Deck</b></a>
</p>
<p>
  <a href="#-what-is-growkaro--its-objective"><b>What is GROWKARO</b></a> ·
  <a href="#-how-growkaro-works-creation-live-showcasing--budget-optimization"><b>How It Works</b></a> ·
  <a href="#-real-example-coca-cola-10-ad-campaign"><b>Coca-Cola Example</b></a> ·
  <a href="#-how-neuroroute-implements-self-optimizing-ai-inference--rag"><b>NeuroRoute &amp; RAG</b></a> ·
  <a href="#-reinforcement-learning-architecture-mab-thompson-sampling--ucb1"><b>RL &amp; MAB</b></a> ·
  <a href="#-live-platform-screenshots"><b>Screenshots</b></a> ·
  <a href="#-verified-benchmarks"><b>Benchmarks</b></a> ·
  <a href="#-full-stack-architecture--supabase-database"><b>Architecture</b></a>
</p>

[![Live](https://img.shields.io/badge/Live%20Demo-Vercel-000000?style=for-the-badge&logo=vercel)](https://spectov-growkaro.vercel.app)
[![Tests](https://img.shields.io/badge/Backend%20Tests-17%2F17%20Passed-10b981?style=for-the-badge)](backend/tests)
[![Next.js](https://img.shields.io/badge/Next.js%2015-14%20App%20Routes-25d6ff?style=for-the-badge)](frontend/src/app)
[![FastAPI](https://img.shields.io/badge/FastAPI-47%20API%20Endpoints-8b5cf6?style=for-the-badge)](backend/app/api/v1)
[![Supabase](https://img.shields.io/badge/Supabase-18%20RLS%20Tables%20%7C%207%20Realtime-74f7b6?style=for-the-badge)](supabase/migrations)

</div>

<br>

![GROWKARO x NeuroRoute End-to-End Architecture](docs/architecture_live_ad_routing.png)

> **Created by [Ayush Dhangar](https://github.com/AYUSHDHANGAR)** (`SPECTOV_GROWKARO`)  
> **🌐 Live Deployment:** [`https://spectov-growkaro.vercel.app`](https://spectov-growkaro.vercel.app) &nbsp;|&nbsp; **🎥 YouTube Walkthrough:** [`https://youtu.be/ifkpT6BM7SE`](https://youtu.be/ifkpT6BM7SE?si=fpcVVv2yUo0J3Rxv) &nbsp;|&nbsp; **📊 Deck:** [`GROWKARO_NeuroRoute_Pitch_Deck.pptx`](docs/GROWKARO_NeuroRoute_Pitch_Deck.pptx)

---

## 🌱 What is GROWKARO & Its Objective

**GROWKARO** is a full-stack **AI marketing, live advertisement showcasing, and dynamic budget optimization platform** built for businesses, marketing teams, and advertisement publishing workflows.

### Core Objective
When businesses launch online campaigns, two things go wrong:
1. They guess which ad copy or platform to publish on without clear benchmark guidance.
2. Traditional A/B testing splits budget **equally across every ad** from start to finish — so weak creatives keep burning money long after better ads emerge.

**GROWKARO's objective** is to fix the entire campaign lifecycle in one workspace: **create structured advertisements**, plan placements using **verified publishing channel benchmarks**, test offline historical logs (`CSV/XLSX`) or **showcase live banners**, automatically shift traffic & budget toward high-performing creatives using **Reinforcement Learning (Thompson Sampling & UCB1)** with **zero overspend**, and generate stakeholder-ready reports (`.pdf`, `.docx`, `.tsv`).

Building on that exact same adaptive routing and atomic budget kernel, **NeuroRoute** extends the platform to **self-optimizing AI inference routing** — choosing the right LLM tier, RAG grounding, visual encoder, safe external tools, and verification steps dynamically per query.

---

## 📢 How GROWKARO Works: Creation, Live Showcasing & Budget Optimization

### 1. Advertisement Creation & Publishing Channel Reference (`/ad-creation`, `/promoter-guide`)
Before spending a single rupee or dollar, GROWKARO helps businesses and ad-publishing teams design and target their campaigns:
* **Ad Creation Studio ([`/ad-creation`](frontend/src/app/ad-creation/page.jsx)):** Select a business category (*Loan & Finance, Food, Local Service, Fashion & Beauty, Education, Travel*), target channel, and campaign objective (*Leads, Sales, Traffic, Awareness*) to generate structured **Headlines, Primary Ad Copy, CTAs, Creative Visual Guides, and 2-Hook A/B Test Plans**.
* **Publishing & Promoter Channel Intelligence ([`/promoter-guide`](frontend/src/app/promoter-guide/page.jsx)):** References industry publishing benchmarks (WordStream, Sender, Search Engine Land, OwlClaw) across **8 promotion & publishing channels** (*Google Search `6.66%`, Facebook Traffic `1.71%`, Facebook Leads `1.71%`, Instagram `1.40%`, TikTok `1.00%`, LinkedIn `0.65%`, Food Blogs/Native `0.35%`, Google Display `0.27%`*) with CPC/CPM/CPL cost signals and multi-tenant organization workspaces so agencies or teams can manage isolated client campaigns.

### 2. Offline Static Data Replay, GrowScore & Report Creation (`/results`, `/optimization`)
GROWKARO works not only on live traffic, but also **offline on static historical campaign data**:
* **Historical Click Matrix Replay:** Upload any `{0, 1}` CSV/XLSX dataset (validated cleanly via `clean_and_validate_dataset` in [`dataset_service.py`](backend/app/services/dataset_service.py)), enter ad impressions/clicks manually, or run the built-in **`10,000 × 10` dataset** ([`advertisement_ctr_binary.csv`](experiments/datasets/advertisement_ctr_binary.csv)).
* **GrowScore (`300–900`) & Plain-English Advice:** Converts CTR, confidence, and audience readiness into owner-friendly bands (*Needs work, Fair, Good, Excellent*), per-ad action suggestions, and saved organization history.
* **Automated Report Exports:** Download full experiment audits and Top-3 promotion summaries directly as **`.pdf` (ReportLab)**, **`.docx` (python-docx)**, or **`.tsv`** impression logs ([`experiments.py`](backend/app/api/v1/experiments.py#L480-L678)), or print clean GrowScore PDF reports ([`report.js`](frontend/src/lib/report.js)).

### 3. Live Ad Showcasing & Click-Driven Optimization (`/live-ad-feed`)
When a campaign goes live, GROWKARO turns static creative testing into a closed real-time feedback loop:
1. **Upload 5–10 Ad Banners:** Upload real image creatives (`PNG/JPG/WEBP/SVG`) with custom headlines, CTAs, and daily/total budgets — or load **6 ready-made sample banners** ([`routes.py`](backend/app/api/v1/routes.py)).
2. **Phase 1 — Fair Cold-Start A/B Warmup (`initial_ab_testing`):** Rotates all creatives evenly (`obs % N`) for the initial warmup window so strong ads are never penalized by cold-start luck.
3. **Phase 2 — Live RL Showcasing (`rl_live_optimization`):** Automatically switches to **Thompson Sampling** or **UCB1** (plus **Contextual Thompson / LinUCB** across 4 visitor segments: *High-Intent Shopper, Mobile Social Scroller, Comparison Reader, Repeat Site Visitor*). Every visitor **Click (`+1`)** or **Skip (`0`)** updates the bandit posterior immediately.
4. **Top-1 Spotlight & Top-3 Promotion:** Spotlights the live **#1 Winning Creative**, triggers autonomous CTR optimization sweeps ([`auto_stream_service.py`](backend/app/services/auto_stream_service.py)), and lets operators click **`Auto-Promote Top 3 (85% Budget)`** to concentrate `[40%, 27%, 18%]` onto the Top 3 banners while reserving `15%` for exploration.

### 4. Performance-Based Dynamic Budget Optimization (`/budget-management`)
Budget shifting is decoupled from reward estimation so performance gains never cause reckless overspending:
* **Static Rank-Weighted Budget Planner (`₹` INR / `$` USD):** Splits any campaign budget across 6 modes (`rank_weighted`, `thompson_sampling`, `ucb`, `epsilon_greedy`, `softmax`, `traditional_ab`).
* **Live Atomic Budget Controller ([`budget_optimizer.py`](backend/app/ml/budget_optimizer.py), [`budget_service.py`](backend/app/services/budget_service.py)):** Every impression reserves CPC upfront via `reserve_budget()` → `settle_budget()` using `Decimal` (`NUMERIC(14, 6)`) double-entry **`BudgetLedger`** records, enforcing total, daily, and per-route caps with zero overspend. Traffic shares rebalance cleanly inside **`[5% min floor .. 75% max cap]`** with `20%` anti-whipsaw damping, exact `100.0000%` sums, manual overrides, and **version rollback**.

---

## 🥤 Real Example: Coca-Cola 10-Ad Campaign

Suppose **Coca-Cola** launches **10 creatives (`Ad 1`–`Ad 10`)** across match-day combos, summer reels, and zero-sugar banners *(illustrative walkthrough applying the balanced 10k benchmark & live showcase workflow)*:

![Coca-Cola 10-Ad Optimization Case Study](docs/chart_cocacola_case_study.png)

1. **Equal A/B Wastes Money:** Giving all 10 ads `10%` each leaves 7 weak creatives burning `70%` of the budget equally (`12.51%` benchmark CTR over `10,000` impressions).
2. **Live Warmup → Smart Budget Shift:** All 10 banners pass through Phase 1 fair testing, then Phase 2 (**Thompson Sampling + Top-3 Promote**) spots the top performers (`Ad 5`, `Ad 2`, `Ad 8`) and focuses **`85%` of spend** onto the Top 3 while preserving `15%` for exploration.
3. **Measured Impact:** In the balanced 10k benchmark comparison, Thompson Sampling converges around round `184` at **`26.17%` CTR** (`2,617` clicks, `78` regret) vs. Equal A/B's **`12.51%`** (`1,251` clicks, `1,444` regret) — more than **2× extra clicks**.

---

## 🧠 How NeuroRoute Implements Self-Optimizing AI Inference & RAG

Alongside advertisement optimization, the platform directly implements the **NeuroRoute Self-Optimizing AI Inference Architecture** inside [`/live-routing`](frontend/src/app/live-routing/page.jsx), [`graph_planner.py`](backend/app/ml/graph_planner.py), and [`graph_executor_service.py`](backend/app/services/graph_executor_service.py).

Instead of sending every prompt down a fixed `Input → Model → Output` chain, NeuroRoute builds a custom computational graph per query:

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

### How Each NeuroRoute Component Works in Execution
1. **Complexity & Risk Estimator ([`ComplexityEstimator`](backend/app/ml/graph_planner.py#L76-L170)):** Evaluates prompt difficulty, high-risk domains (`finance`, `medical`, `legal`, `security`, `compliance`, `math`), visual modality requests (`vision`/`image`), retrieval cues, and tool expressions — assigning a per-query budget cap (`$0.005` easy, `$0.025` moderate, `$0.08` high-risk).
2. **Dynamic Graph Planner + Contextual RL ([`ComputationalGraphPlanner`](backend/app/ml/graph_planner.py#L173-L300)):** Pairs Contextual Bandit routing (`LinUCB` / `Contextual Thompson Sampling`) with latency SLAs to construct the exact DAG needed:
   * **Easy Pathway (`~120 ms`):** `ComplexityEstimator` → Small Fast Model (`route-a-small`). Skips RAG, tools, and verification.
   * **Moderate Pathway (`~600 ms`):** `ComplexityEstimator` → **TF-IDF RAG Retriever** + **Safe AST Math/ROI Tool** → Medium Model (`route-b-rag`).
   * **High-Risk / Visual Pathway (`~2.5 s`):** `ComplexityEstimator` → **Visual Encoder** + **TF-IDF RAG** + **AST/ROI Tool** → Reasoning Model (`route-c-reasoning`) + **Verifier Gate** (`route-d-verified`).
3. **RAG Architecture & Deterministic Tools ([`inference_service.py`](backend/app/services/inference_service.py), [`tools.py`](backend/app/ml/tools.py)):**
   * **TF-IDF Cosine Knowledge Retrieval (`retrieve_rag_context`):** Tokenizes and scores curated domain knowledge documents via TF-cosine similarity (`top_k=2`) whenever grounding is required (`0 ms` overhead when skipped).
   * **Safe AST Math & ROI Calculator (`safe_evaluate_math`, `run_deterministic_external_tool`):** Parses arithmetic safely using Python's `ast` module (zero `eval()`), computes campaign ROI from `spend`/`revenue` parameters, and checks structured inputs.
   * **Optional Reference Scoring:** When a `reference_answer` is supplied, `_evaluate_quality_deterministically()` scores token overlap (`reference_benchmark`) alongside verification checks.
4. **Confidence Check & Atomic Auto-Escalation ([`estimate_execution_confidence`](backend/app/ml/graph_planner.py#L303-L336)):**
   * Calibrates execution confidence (`0.05–0.99`) from model-complexity alignment, RAG grounding, tool success, and verifier status.
   * **Early Termination:** Stops immediately when `confidence >= confidence_threshold` (**`94.33%`** of benchmark queries).
   * **Automatic Escalation:** When confidence falls short, atomically reserves step budget (`esc1` → `esc2`) and escalates (`small → medium → reasoning → verifier`), backed by a `3`-failure `30s` route circuit breaker and safe zero-cost budget fallback.

---

## 🔬 Reinforcement Learning Architecture (MAB, Thompson Sampling & UCB1)

Both **GrowKaro Ad Selection** and **NeuroRoute AI Routing** learn online through **Multi-Armed Bandit (MAB)** Reinforcement Learning — eliminating the linear $O(T)$ regret of Equal A/B testing in favor of logarithmic $O(\ln T)$ regret.

### Why Thompson Sampling & UCB1 Are Our Core Engines
* **Thompson Sampling (`OnlineThompsonSamplingPolicy` in [`thompson_sampling.py`](backend/app/ml/thompson_sampling.py)):**
  * Tracks conjugate **Beta(`α`, `β`)** posteriors for binary `{0, 1}` ad clicks (`α += 1` on click, `β += 1` on skip) and **Normal-Inverse-Gamma (`GaussianArmPosterior`)** posteriors for continuous multi-objective rewards.
  * Every round samples $\theta_i \sim \text{Posterior}_i$ and picks $\arg\max_i \theta_i$ — rapidly shifting traffic to winning creatives/routes while still naturally testing uncertain options.
* **UCB1 (`OnlineUCBPolicy` in [`ucb.py`](backend/app/ml/ucb.py)):**
  * Deterministic optimism under uncertainty: $\text{Score}_i = \bar{r}_i + \sqrt{\frac{1.5 \ln(t)}{N_i}}$. Ensures every cold-start creative or route is explored systematically before locking onto the top performer.
* **Contextual Bandits — LinUCB & Contextual Thompson Sampling ([`contextual_bandit.py`](backend/app/ml/contextual_bandit.py)):**
  * Extracts a normalized **10-D context vector** (`bias`, `query_length_norm`, `complexity_estimate`, `requires_retrieval`, `requires_tool`, `reasoning_difficulty`, `latency_urgency`, `budget_headroom`, `domain_fit`, `availability_ratio`), updating per-arm ridge regression matrices (`A`, `b` / `B`, `f`) so different visitor segments or query types route to their best respective arm.
* **Classic Baselines (`simulation.py`):** Includes **Epsilon-Greedy (`ε = 0.1`)**, **Softmax (Boltzmann, $\tau = 0.15$)**, **Random**, and **Fixed Route / Equal A/B** for transparent offline benchmarking.
* **Quality-Gated Multi-Objective Reward ([`reward_model.py`](backend/app/ml/reward_model.py)):**

$$R = w_q \cdot \text{Quality} - w_l \cdot \frac{\text{Latency}}{L_{\max}} - w_c \cdot \frac{\text{Cost}}{C_{\max}} - w_f \cdot \mathbb{1}_{\text{fail}}$$

Outputs below `quality_threshold` or failed executions are clamped strictly negative so fast broken responses can never earn positive reinforcement.

---

## 📸 Live Platform Screenshots

| Live Ad Creative Optimizer (`/live-ad-feed`) | Top-1 Spotlight & Top-3 85% Promotion (`/live-ad-feed`) |
| :---: | :---: |
| ![Live Ad Feed CTR Rebalance](docs/screenshots/SS2_LiveAdFeed_CTR_Rebalance.png) | ![Top-1 Winner and Top-3 Promotion Board](docs/screenshots/SS4_Top1_Winner_And_Top3_Promotion.png) |

| Static RL vs. A/B Benchmark (`/optimization`) | Self-Optimizing Graph & Escalation (`/live-routing`) |
| :---: | :---: |
| ![Optimization RL vs AB Comparison](docs/screenshots/SS3_Optimization_RL_Benchmark.png) | ![Live Routing Auto-Escalation](docs/screenshots/SS1_LiveRouting_AutoEscalation.png) |

---

## 📈 Verified Benchmarks

Reproduce Suites 1–3 via [`run_benchmarks.py`](experiments/benchmarks/run_benchmarks.py) (`python experiments/benchmarks/run_benchmarks.py`), outputting [`latest_benchmark_results.json`](experiments/benchmarks/latest_benchmark_results.json).

### 1. NeuroRoute Self-Optimizing Graph vs. Fixed Pipelines (`300` Mixed Queries, `$3.00` Cap)
Source: [`run_self_optimizing_graph_benchmark`](backend/app/ml/simulation.py)

| Pipeline | Avg Quality | Avg Speed | Total Cost | Queries Completed | Budget Used | Reward Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `fixed_small_only` | `0.5802` | `120.0 ms` | `$0.3600` | `49.67%` | `12.0%` | `2.76` |
| `fixed_medium_rag` | `0.8359` | `600.0 ms` | `$1.4100` | `100.0%` | `47.0%` | `138.08` |
| `fixed_large_verified` | `0.4805` | `1282.35 ms` | `$2.9835` | `51.0%` | `99.45%` *(exhausted)* | `-61.15` |
| **`neuroroute_self_optimizing_graph`** | **`0.9034`** | `811.83 ms` | `$2.0318` | **`100.0%`** | `67.73%` | **`145.36 (+5.27% Lift)`** |

> Fixed large models exhaust the `$3.00` cap at `51%` completion. **NeuroRoute** finishes **`100%`** of queries at higher quality (`0.9034`), early-terminating **`94.33%`** cleanly and escalating only **`5.67%`**.

### 2. 6-Strategy AI Inference Routing (`400` Queries, `$5.00` Cap)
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

### 3. GrowKaro Historical Ad Replay (`advertisement_ctr_binary.csv`, `10,000 × 10` Matrix)
Source: [`latest_benchmark_results.json`](experiments/benchmarks/latest_benchmark_results.json) & [`advertisement_ctr_binary.csv`](experiments/datasets/advertisement_ctr_binary.csv) *(raw matrix where `Ad 10` is the dominant `61.99%` arm)*

| Policy | Execution Mode | Empirical CTR | Total Clicks | Pseudo-Regret | Best Arm | Convergence Round |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Thompson Sampling** | `historical_replay` | **`61.64%`** | **`6,164`** | **`35`** | `Ad 10` | Round `250` |
| **UCB1** | `historical_replay` | `61.24%` | `6,124` | `75` | `Ad 10` | Round `276` |
| **Softmax** | `historical_replay` | `59.09%` | `5,909` | `290` | `Ad 10` | Round `250` |
| **Epsilon-Greedy** | `historical_replay` | `57.39%` | `5,739` | `460` | `Ad 10` | Round `250` |
| **Random Baseline** | `historical_replay` | `18.17%` | `1,817` | `4,382` | `Ad 5` | — |
| **Fixed Route** | `historical_replay` | `17.03%` | `1,703` | `4,496` | `Ad 1` | Round `250` |

### 4. GrowKaro UI Balanced Ad Suite (`10,000 × 10` Default Comparison View)
Source: [`bandit-algorithms.js`](frontend/src/lib/bandit-algorithms.js) *(balanced CTR profile displayed in `/optimization` prior to uploading a custom CSV or replaying the raw matrix)*

| Algorithm | Plain-English Idea | Measured CTR | Total Clicks | Regret | Convergence & Lift vs. A/B |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Thompson Sampling** | Samples `Beta(α, β)` curves; locks onto winners fast | **`26.17%`** | **`2,617`** | **`78`** | Round `184` (**`+109.2%`** extra clicks) |
| **UCB1** | Empirical CTR + uncertainty exploration bonus | `21.78%` | `2,178` | `517` | Round `342` (`+74.1%`) |
| **Epsilon-Greedy (`ε=0.1`)** | Exploits best `90%`; tests randomly `10%` | `20.37%` | `2,037` | `658` | Round `510` (`+62.8%`) |
| **Softmax** | Boltzmann probability split ($\tau = 0.15$) | `16.66%` | `1,666` | `1,029` | Round `780` (`+33.2%`) |
| **Traditional A/B** | Splits traffic equally (`10%` each) | `12.51%` | `1,251` | `1,444` | Never adapts *(Baseline)* |

---

## 🧩 Full-Stack Architecture & Supabase Database

![Full-Stack System & Cloud Deployment Architecture](docs/architecture_system_stack.png)

### Live Execution Sequence (Shared Ad & AI Routing Flow)

```mermaid
sequenceDiagram
    participant V as Live Visitor / Client
    participant R as Live Orchestrator (Phase 1 / Phase 2 RL)
    participant B as Atomic BudgetLedger
    participant O as BudgetOptimizer + Recharts UI

    V->>R: Serve Next Ad Banner or Execute AI Query
    alt Phase 1: Fair A/B Warmup (obs < warmup_ab_rounds)
        R->>R: Rotate creatives evenly (obs % N) -> Unbiased cold-start data
    else Phase 2: RL / Computational Graph Routing
        R->>R: Score via Thompson / UCB1 / LinUCB (+ DAG Planner for AI Queries)
    end
    R->>B: reserve_budget() (Checks total, daily & per-route caps -> fallback if tight)
    B-->>V: Displays Winning Ad Banner (or AI Graph Output)
    V->>R: Visitor Click (+1) / Skip (0) or Quality Feedback -> settle_budget()
    R->>O: Update Bandit Posterior -> Bump Policy vN
    O-->>V: Rebalance [5% Floor..75% Cap] / Top-3 85% + Live Chart Refresh
```

### Tech Stack & Scale
* **Frontend (`14` App Routes):** Next.js 15, React 19, Tailwind CSS, Recharts, GSAP, Framer Motion, Lucide Icons (`/ad-creation`, `/promoter-guide`, `/results`, `/optimization`, `/experiments`, `/live-ad-feed`, `/live-routing`, `/budget-management`, `/dashboard`, `/analytics`, `/admin`, `/login`, `/signup`, `/`)
* **Backend (`47` HTTP Endpoints · `9` ML Modules · `12` Services):** Python, FastAPI, SQLAlchemy (`Decimal` monetary math), NumPy, SciPy, Pandas, OpenPyXL, ReportLab (PDF), python-docx (Word), Matplotlib
* **Database, Auth & Realtime:** Supabase PostgreSQL (**18 RLS-isolated tables**, **7 Realtime publications**, atomic row-locking PL/pgSQL RPCs) with SQLite WAL local dev support
* **Security & Automated Tests (`17/17` Passed):** Dual JWT auth (Supabase Auth + HS256/`bcrypt`), server-side org isolation, SHA-256 prompt hashing (`hash_only`), sliding-window rate limiter, `3`-failure `30s` circuit breakers, verified in [`backend/tests`](backend/tests)
* **Provider & Serverless Modes:** `NEUROROUTE_PROVIDER_MODE=mock` enables deterministic zero-cost evaluation by default (`live` enables OpenAI / Gemini); when `BACKEND_API_URL` is unset on Vercel, [`standalone-backend.js`](frontend/src/lib/standalone-backend.js) provides full serverless browser execution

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

---

## 🚀 Run Locally & Verify Tests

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

### Run Backend Tests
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
│   ├── app/                 # 14 App Routes: /ad-creation, /promoter-guide, /results, /optimization, /experiments,
│   │                        # /live-ad-feed, /live-routing, /budget-management, /dashboard, /analytics, /admin, /login, /signup, /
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
