# GROWKARO × NeuroRoute (`SPECTOV_GROWKARO`)

> **Self-Optimizing AI Inference Computational Graph & Live Multi-Armed Bandit Advertisement Budget Optimizer**  
> Evolved from [`Growkaro-AI-POWERED-Advertisemnt_optimization-Managemnet_system`](https://github.com/AYUSHDHANGAR/Growkaro-AI-POWERED-Advertisemnt_optimization-Managemnet_system) into a full-stack, multi-tenant **Next.js 15 + FastAPI + Supabase Cloud** platform.

[![Tests](https://img.shields.io/badge/Pytest-17%20Passed-10b981?style=for-the-badge)](backend/tests)
[![Next.js](https://img.shields.io/badge/Next.js%2015-18%20Routes%20Built-25d6ff?style=for-the-badge)](frontend/src/app)
[![Supabase](https://img.shields.io/badge/Supabase-18%20RLS%20Tables%20%7C%207%20Realtime-74f7b6?style=for-the-badge)](supabase/migrations)
[![License](https://img.shields.io/badge/Mode-Local%20Mock%20%2B%20Live%20LLM-f59e0b?style=for-the-badge)](.env.example)

---

## 1. The Problem We Solve

Modern AI applications lock every query onto a single static pipeline (`Input → Large Model → Output`), wasting latency and spend on simple queries while failing ungrounded or high-risk inputs. Similarly, traditional digital advertising splits campaign spend uniformly (`A/B testing`), burning budget on low-CTR creatives.

**GROWKARO × NeuroRoute** replaces static pipelines with two tightly unified optimization engines:
1. **Self-Optimizing AI Computational Graph (`/live-routing`):** Dynamically inspects every prompt at runtime and constructs a per-input execution DAG across lightweight models, **TF-IDF RAG**, **Visual Processing**, **Safe AST/ROI Tools**, **Cross-Verification**, **Confidence Estimation**, and **Atomic Multi-Hop Auto-Escalation**.
2. **Live Website Ad Creative & Budget Optimizer (`/live-ad-feed`):** Allows marketers to upload **5–10 product ad images**, runs a fair **Phase 1 Initial A/B Testing Warmup** (`warmup_ab_rounds`), hands off automatically to **Phase 2 Online Reinforcement Learning** (`Thompson Sampling`, `UCB1`, `Contextual Thompson`, `LinUCB`), shifts spend dynamically under hard guardrails, promotes the **Top 3 Winners**, and exports **100+ impression reports (`.pdf`, `.docx`, `.tsv`)**.

---

## 2. Dynamic Computational Graph Architecture

Every AI inference request follows the adaptive 6-stage pipeline in [`graph_planner.py`](backend/app/ml/graph_planner.py) and [`graph_executor_service.py`](backend/app/services/graph_executor_service.py):

```mermaid
flowchart LR
    A["Input Prompt & Modalities"] --> B["Complexity & Risk Estimator"]
    B --> C{"Dynamic Graph Planner"}
    C -->|"Easy < 0.35"| D["Small Model (Route A · ~120 ms)"]
    C -->|"Moderate < 0.70"| E["Visual / TF-IDF RAG / AST Tool -> Medium Model (Route B)"]
    C -->|"High Risk >= 0.70"| F["Visual + RAG + ROI Tool -> Reasoning + Verifier (Route C/D)"]
    D --> G["Confidence Check Gate"]
    E --> G
    F --> G
    G -->|"conf >= threshold"| H["Early Termination"]
    G -->|"conf < threshold"| I["Atomic Step-Tag Reservation -> Auto-Escalate Tier"]
    I --> G
```

### Runtime Decisions Automated Per Request
| Challenge Question | Implemented Code Mechanism |
| :--- | :--- |
| **Which model should run?** | `ComplexityEstimator` + `ComputationalGraphPlanner` picks `small` (`route-a-small`), `medium` (`route-b-rag`), or `reasoning` (`route-c-reasoning`), blended with `OnlinePolicyRegistry` bandit scores & latency SLA. |
| **Whether retrieval is necessary?** | Keyword & context detection triggers `retrieve_rag_context()` ([`inference_service.py`](backend/app/services/inference_service.py)) using TF-cosine ranking. |
| **Whether visual processing is required?** | Detects `vision` modality or visual prompt cues (`screenshot`, `chart`, `image`, `diagram`) cleanly (Visual-only UI, no audio noise). |
| **Whether an external tool is invoked?** | Detects arithmetic expressions or `spend=... revenue=...` queries and executes AST-safe math / ROI evaluation ([`tools.py`](backend/app/ml/tools.py), zero `eval()`). |
| **Whether another model verifies?** | Attaches the Cross-Verification & Safety Gate (`route-d-verified`) on high-risk or `complexity >= 0.70` inputs. |
| **How much budget is allocated?** | Assigns tier ceilings (`$0.005` easy, `$0.025` moderate, `$0.08` high-risk) and atomically reserves each hop via `step_tag` (`init`, `esc1`, `esc2`) in [`budget_service.py`](backend/app/services/budget_service.py). |
| **When to stop reasoning?** | `estimate_execution_confidence()` checks capability alignment, RAG grounding, tool checks, and verification — terminating early once `confidence >= confidence_threshold`, or auto-escalating up to `max_escalations`. |

---

## 3. Verified Measurable Results & Benchmarks

### A. Self-Optimizing Graph vs. Fixed Pipelines (`300` Mixed Queries, `$3.00` Budget Cap, `seed=42`)
Source: [`run_self_optimizing_graph_benchmark`](backend/app/ml/simulation.py) (`/api/v1/static/graph-benchmark`)

| Pipeline Strategy | Avg Quality | Avg Latency | Total Cost | Success Rate | Budget Used | Cumulative Reward |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `fixed_small_only` | `0.5802` | `120.0 ms` | `$0.3600` | `49.67%` | `12.0%` | `2.76` |
| `fixed_medium_rag` | `0.8359` | `600.0 ms` | `$1.4100` | `100.0%` | `47.0%` | `138.08` |
| `fixed_large_verified` | `0.4805` | `1282.35 ms` | `$2.9835` | `51.0%` | `99.45%` *(exhausted)* | `-61.15` |
| **`neuroroute_self_optimizing_graph`** | **`0.9034`** | `811.83 ms` | `$2.0318` | **`100.0%`** | `67.73%` | **`145.36 (+5.27% Lift)`** |

> Running the largest verified model on every request exhausts the `$3.00` budget halfway through (`51%` success, negative `-61.15` reward). NeuroRoute early-terminates **94.33%** of queries, escalates **5.67%**, and achieves the highest quality (`90.34%`) with `100%` completion.

### B. GrowKaro RL Multi-Model Ad Benchmark (`10,000 × 10` Historical CTR Dataset)
Source: [`experiments/datasets/advertisement_ctr_binary.csv`](experiments/datasets/advertisement_ctr_binary.csv) & [`bandit-algorithms.js`](frontend/src/lib/bandit-algorithms.js)

| Algorithm | CTR (%) | Total Clicks | Cumulative Regret | Lift vs. Static A/B |
| :--- | :---: | :---: | :---: | :---: |
| **Thompson Sampling (Bayesian RL)** | **`26.17%`** | **`2,617`** | **`78`** | **`+109.2%`** |
| **UCB1 (Upper Confidence Bound)** | `21.78%` | `2,178` | `517` | `+74.1%` |
| **Epsilon-Greedy ($\epsilon = 0.1$)** | `20.37%` | `2,037` | `658` | `+62.8%` |
| **Softmax (Boltzmann)** | `16.66%` | `1,666` | `1,029` | `+33.2%` |
| **Traditional A/B Testing** | `12.51%` | `1,251` | `1,444` | Baseline (`0%`) |

---

## 4. Live System Screenshots

### Self-Optimizing Graph & Multi-Hop Auto-Escalation (`/live-routing`)
![Live Routing Auto-Escalation](docs/screenshots/SS1_LiveRouting_AutoEscalation.png)

### Live Website 5–10 Ad Image Optimizer & Rebalanced CTR Leaderboard (`/live-ad-feed`)
![Live Ad Feed CTR Rebalance](docs/screenshots/SS2_LiveAdFeed_CTR_Rebalance.png)

### Live Top-1 Thompson Winner Spotlight & Top-3 Promotion Board (`/live-ad-feed`)
![Top-1 Winner and Top-3 Promotion Board](docs/screenshots/SS4_Top1_Winner_And_Top3_Promotion.png)

### GrowKaro Multi-Model RL vs. Traditional A/B Benchmark (`/optimization`)
![Optimization RL vs AB Comparison](docs/screenshots/SS3_Optimization_RL_Benchmark.png)

---

## 5. Multi-Objective Math, Guardrails & Multi-Tenant Architecture

* **Multi-Objective Reward ([`reward_model.py`](backend/app/ml/reward_model.py)):**
  $$R = 0.60 \cdot \text{Quality} - 0.15 \cdot \min\left(1, \frac{\text{Latency}}{4000}\right) - 0.20 \cdot \min\left(1, \frac{\text{Cost}}{\$0.05}\right) - 0.35 \cdot \text{FailureFlag}$$
  Enforces a **quality safety gate** (`quality_threshold = 0.45`): failed or low-quality responses receive a negative penalty ($\le -0.05$) regardless of low cost/latency.
* **Two-Phase Ad Creative Lifecycle (`/live-ad-feed`):**
  1. **Phase 1 — Initial A/B Testing Warmup:** First `3 × N` impressions cycle equally across all `N` uploaded ad images (`initial_ab_testing`) to eliminate cold-start bias.
  2. **Phase 2 — Online RL & Budget Concentration:** Automatically transitions (`ab_to_rl_handoff`) to the selected RL policy (`thompson_sampling`, `ucb`, `linucb`, `contextual_thompson_sampling`). `BudgetAllocationOptimizer` ([`budget_optimizer.py`](backend/app/ml/budget_optimizer.py)) projects allocations onto `[min_exploration=5%, max_cap=75%]` with `20%` per-step damping and exact `Decimal("100.0000")` normalization. Operators can also trigger 1-click **`Auto-Promote Top 3 (85% Budget)`** and download **`.pdf`**, **`.docx`**, or **`.tsv`** telemetry reports after `100+` impressions.
* **Strict Multi-Tenant Isolation & Atomic Ledger:**
  * Every signup ([`/signup`](frontend/src/app/signup/page.jsx) → [`auth.py`](backend/app/api/v1/auth.py)) creates an isolated `Organization`, `OrganizationMember(role="owner")`, and two private starter experiments scoped by `actor.organization.id` (`403` on header spoofing, `404` on cross-org access).
  * Budget reservations (`reserve_budget` / `settle_budget`) enforce `chk_budget_never_overspent` and idempotency keys (`reserve:<req_id>[:step_tag]`).

---

## 6. Hackathon Technical Transparency (Real Logic vs. Simulated Adapters)

To ensure clear engineering transparency during evaluation:
* **100% Real & Persisted Code:** Contextual/Bayesian bandit math (`LinUCBPolicy`, `ContextualThompsonSamplingPolicy`, `OnlineThompsonSamplingPolicy`, `OnlineUCBPolicy`), 6-stage `ComputationalGraphPlanner`, AST/ROI math evaluator, double-entry `BudgetLedger` locking, Top-3 allocation controller, multi-tenant JWT/org isolation, CSV dataset validator, `.pdf`/`.docx`/`.tsv` exports, and **17/17 passing backend tests** (`pytest -v`).
* **Explicitly Configurable Mock & Simulation Layer (Default Local Mode):**
  * `NEUROROUTE_PROVIDER_MODE=mock` uses deterministic latency/quality adapters (`deterministic_mock`) alongside TF-cosine retrieval over 5 curated knowledge docs so demos never break from missing API credits. Adapters for live OpenAI (`gpt-4o-mini` / `o3-mini`) and Google Gemini (`gemini-2.5-flash`) in [`inference_service.py`](backend/app/services/inference_service.py) activate automatically when `NEUROROUTE_PROVIDER_MODE=live` and API keys are supplied.
  * `VisionAudioProcessor` in [`graph_executor_service.py`](backend/app/services/graph_executor_service.py) models multimodal latency/cost scheduling rather than running an external vision encoder.
  * `Auto-Stream` and `Simulate 25/100 Visitors` synthesize realistic binary clicks (`rng.random() < true_p`), whereas manual **Click Ad (+1 Conversion)** / **Skip** buttons record real human interactions.
  * Live Supabase Cloud PostgreSQL migrations (`001`–`003`, 18 RLS tables, 7 Realtime tables) are provisioned and verified; local FastAPI defaults to SQLite WAL (`DATABASE_URL=sqlite:///./neuroroute.db`) until the Postgres password URI is populated in `backend/.env`.

---

## 7. Quick Start (Local Setup & Verification)

### Prerequisites
* Python `3.11+` (`backend/.venv` already pre-configured locally)
* Node.js `18+` & `npm`

### 1. Start FastAPI Backend
```powershell
cd d:\GROWKARO\NeuroRoute\backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```
API docs available at `http://127.0.0.1:8000/docs`.

### 2. Start Next.js 15 Frontend
```powershell
cd d:\GROWKARO\NeuroRoute\frontend
npm install
npm run dev
```
Open `http://localhost:3000` (use `/signup` for a fresh isolated workspace or **Fill Local Dev Demo Admin** on `/login` with `admin@neuroroute.ai`).

### 3. Run Verification Suite
```powershell
cd d:\GROWKARO\NeuroRoute\backend
.\.venv\Scripts\pytest.exe -v

cd d:\GROWKARO\NeuroRoute\frontend
npm run build
```

### 4. Docker Compose & Supabase Migrations
* **Docker:** `docker compose up --build -d` (see [`docker-compose.yml`](docker-compose.yml)).
* **Supabase PostgreSQL:** Apply [`001_initial_schema.sql`](supabase/migrations/001_initial_schema.sql), [`002_rls_and_functions.sql`](supabase/migrations/002_rls_and_functions.sql), [`003_dynamic_graph_and_automation.sql`](supabase/migrations/003_dynamic_graph_and_automation.sql), and [`seed.sql`](supabase/seed.sql).

---

## 8. Hackathon Pitch & Presentation Materials (`docs/`)
* [`GROWKARO_SPECTOV_Architecture_And_Demo_Guide.docx`](docs/GROWKARO_SPECTOV_Architecture_And_Demo_Guide.docx) — Full architecture walkthrough, judge Q&A, and 5-minute Hinglish live video script.
* [`GROWKARO_SPECTOV_Presentation.pptx`](docs/GROWKARO_SPECTOV_Presentation.pptx) — 13-slide executive hackathon deck with architecture diagrams and screenshots.
* [`GROWKARO_Hinglish_All_18_QA_Live_Guide.pptx`](docs/GROWKARO_Hinglish_All_18_QA_Live_Guide.pptx) — Complete 14-slide Hinglish walkthrough answering all 18 architecture, live-ad, and hackathon judge cross-questions.

---

## 9. Exact Codebase Implementation Map (Where NeuroRoute Lives)

| Layer & Capability | Exact Module / File | Key Functions & Responsibilities |
| :--- | :--- | :--- |
| **Complexity Estimator & Graph Planner** | [`graph_planner.py`](backend/app/ml/graph_planner.py) | `ComplexityEstimator.assess()`, `ComputationalGraphPlanner.build_plan()`, `estimate_execution_confidence()` |
| **Graph Execution & Auto-Escalation** | [`graph_executor_service.py`](backend/app/services/graph_executor_service.py) | `execute_dynamic_computational_graph()` (`step_tag` hops `init`/`esc1`/`esc2`, Verifier, Confidence gate) |
| **Unified Live Router & Phase Controller** | [`routing_service.py`](backend/app/services/routing_service.py) | `handle_live_inference_request()` (Phase 1 Initial A/B warmup → Phase 2 Bandit selection, Routes A–D vs `live_ads` fork) |
| **Deterministic AST / ROI Tools** | [`tools.py`](backend/app/ml/tools.py) | `safe_evaluate_math()`, `run_deterministic_external_tool()` (`ast_math_calculator`, `campaign_roi_calculator`, `structured_validator`) |
| **RAG Retriever, Route Execution & Circuit Breaker** | [`inference_service.py`](backend/app/services/inference_service.py) | `retrieve_rag_context()`, `execute_route()` (mock + OpenAI/Gemini), `is_circuit_open()`, `_record_circuit_outcome()` |
| **Online RL Policies** | [`contextual_bandit.py`](backend/app/ml/contextual_bandit.py), [`thompson_sampling.py`](backend/app/ml/thompson_sampling.py), [`ucb.py`](backend/app/ml/ucb.py), [`policy_registry.py`](backend/app/ml/policy_registry.py) | `ContextualThompsonSamplingPolicy`, `LinUCBPolicy`, `OnlineThompsonSamplingPolicy`, `OnlineUCBPolicy`, `OnlinePolicyRegistry` |
| **Multi-Objective Reward & Guardrailed Budget** | [`reward_model.py`](backend/app/ml/reward_model.py), [`budget_optimizer.py`](backend/app/ml/budget_optimizer.py), [`budget_service.py`](backend/app/services/budget_service.py) | `compute_multi_objective_reward()`, `BudgetAllocationOptimizer.compute_candidate_allocation()`, `reserve_budget()`, `settle_budget()` |
| **Live Ad Showcase, Sweeps & Reports** | [`routes.py`](backend/app/api/v1/routes.py), [`inference.py`](backend/app/api/v1/inference.py), [`experiments.py`](backend/app/api/v1/experiments.py), [`auto_stream_service.py`](backend/app/services/auto_stream_service.py) | `/ad-showcase/upload`, `/ad-showcase/sample-creatives`, `/simulate-visitors`, `/automation/ctr-sweep`, `/report.pdf`, `.docx`, `.tsv` |
| **Interactive Next.js 15 UI** | [`live-routing/page.jsx`](frontend/src/app/live-routing/page.jsx), [`live-ad-feed/page.jsx`](frontend/src/app/live-ad-feed/page.jsx), [`optimization/page.jsx`](frontend/src/app/optimization/page.jsx), [`budget-management/page.jsx`](frontend/src/app/budget-management/page.jsx), [`dashboard/page.jsx`](frontend/src/app/dashboard/page.jsx) | Visual-only graph controls, 5–10 banner uploader, Top-1 Spotlight, Top-3 Promotion Board (`85%` budget focus), 5-algorithm planner |
| **Supabase PostgreSQL Migrations** | [`001_initial_schema.sql`](supabase/migrations/001_initial_schema.sql), [`002_rls_and_functions.sql`](supabase/migrations/002_rls_and_functions.sql), [`003_dynamic_graph_and_automation.sql`](supabase/migrations/003_dynamic_graph_and_automation.sql) | 18 org-isolated RLS tables (`graph_execution_traces`, `live_ctr_automation_events`, `budget_ledger`), 7 Realtime tables, multi-hop RPC |

---

## 10. Live 5-Minute Hackathon Demo Script Outline
1. **`0:00 – 0:45` Problem Hook (`/`)**: Contrast static LLM waste & equal-split A/B burn against **GROWKARO × NeuroRoute**.
2. **`0:45 – 2:10` NeuroRoute Self-Optimizing Graph (`/live-routing`)**: Run an **Easy** query (small model, RAG/Tool/Verifier bypassed), a **Moderate + AST/ROI** query (`346.0` / `230% ROI`), and an **Auto-Escalation** query (`confidence < 0.96` escalating hop-by-hop across `route-a-small` → `route-b-rag` → `route-c-reasoning`), then inspect `/optimization`'s `+5.27%` cumulative reward lift vs fixed pipelines.
3. **`2:10 – 4:00` Live Website Ad Optimization (`/live-ad-feed`)**: Upload **5–10 ad images** (or click **Load 6 Ready-Made Ad Banners**), show **Phase 1: Initial A/B Equal Split**, click **Click Ad (+1 Conversion)** manually, then click **Simulate 100 Visitors** → watch transition to **Phase 2: Live RL (`thompson_sampling`)**, show **Top-1 Winner Spotlight & Utilized Budget**, click **Auto-Promote Top 3 (85% Budget)**, switch live engine to **UCB1**, and export **Word / TSV** report.
4. **`4:00 – 5:00` GrowKaro RL & Multi-Tenant Proof (`/results`, `/budget-management`, `/admin`)**: Highlight **26.17% Thompson CTR vs 12.51% A/B** (`10k × 10` dataset), INR/USD guardrailed splits, and strict organization isolation (`17/17` pytest passing, Supabase RLS).
