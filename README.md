# GROWKARO × NeuroRoute (`SPECTOV_GROWKARO`)

> **Live AI Advertisement Display, Dynamic Budget Optimization & Self-Optimizing AI Inference Architecture**  
> **Author & Sole Creator:** **Ayush Dhangar** · Built with **Next.js 15 + FastAPI + Online Reinforcement Learning + Supabase PostgreSQL (18 RLS Tables)**

[![Tests](https://img.shields.io/badge/Pytest-17%20Passed-10b981?style=for-the-badge)](backend/tests)
[![Next.js](https://img.shields.io/badge/Next.js%2015-14%20App%20Routes-25d6ff?style=for-the-badge)](frontend/src/app)
[![Supabase](https://img.shields.io/badge/Supabase-18%20RLS%20Tables%20%7C%207%20Realtime-74f7b6?style=for-the-badge)](supabase/migrations)
[![License](https://img.shields.io/badge/Ad%20Lift-%2B109.2%25%20vs%20A%2FB-f59e0b?style=for-the-badge)](#6-verified-results--benchmarks)

![GROWKARO x NeuroRoute End-to-End Architecture](docs/architecture_live_ad_routing.png)

---

## 1. What Is GrowKaro? (The Problem & Plain-English Idea)

Think of a company launching **10 different banner ads** online with a fixed **\$1,000 / ₹1,000 budget**.

* **Why Traditional A/B Testing Fails:** Standard A/B testing sends **equal traffic and equal budget (`10%` each)** to every ad for the whole campaign. Even when **7 ads are failing** and **2–3 ads are getting almost all the clicks**, equal testing keeps burning money on the losers — yielding only **`12.51%` CTR** and **`1,444` lost clicks (regret)** over `10,000` rounds.
* **How GrowKaro Solves This:** Instead of waiting until a campaign ends, **GrowKaro** treats every ad banner like an arm in a **Multi-Armed Bandit (Reinforcement Learning)** system:
  1. **Which ad should display right now?** Shows an unbiased starter round across all ads, then immediately shifts live visitor traffic toward whichever creatives are actually earning clicks.
  2. **How should budget shift in real time?** Automatically increases budget share for winning ads and shrinks losing ads down to a safe exploration floor (`5%`), never overspending a single cent.
  3. **How do offline datasets & reports work?** Replays historical `{0, 1}` click CSVs across 5 algorithms, computes exact campaign splits across 6 budget formulas, highlights the **Top-1 Winner**, promotes **Top-3 (`85%` focus)** in one click, and exports `.pdf`, `.docx`, and `.tsv` audits.

---

## 2. How Live Advertisement Display, Optimization & Budget Shifting Work (`/live-ad-feed`)

Every time a brand uploads real ad banners on **`/live-ad-feed`**, the platform executes a closed real-time optimization loop inside [`routing_service.py`](backend/app/services/routing_service.py), [`online_learning_service.py`](backend/app/services/online_learning_service.py), [`allocation_service.py`](backend/app/services/allocation_service.py), and [`budget_optimizer.py`](backend/app/ml/budget_optimizer.py):

```mermaid
flowchart LR
    U["1. Upload 5-10 Ad Banners + Total/Daily Budget"] --> P1["2. Phase 1: Equal A/B Warmup (initial_ab_testing)"]
    P1 -->|"warmup_ab_rounds Reached (ab_to_rl_handoff)"| P2["3. Phase 2: RL Picker (Thompson / UCB1 / Contextual)"]
    P2 -->|"Score = Bandit + 0.05 x Alloc pct"| R["4. Atomic reserve_budget() + Render Winning Ad"]
    R -->|"Click = +1 or Skip = 0"| F["5. Update Beta Posterior & CTR Metrics Live"]
    F -->|"Guardrailed Rebalance"| B["6. New Alloc vN [5% Floor..75% Cap] or Top-3 85%"]
    B --> P2
```

### Step-by-Step: How the Website Decides Which Ad to Show & How Money Shifts
1. **Upload Creatives & Campaign Budget ([`routes.py`](backend/app/api/v1/routes.py)):**  
   Upload **5–10 ad images** (or generate 6 sample banners via `/ad-showcase/sample-creatives`) with headlines, CTAs, target channels, and a total/daily campaign budget.
2. **Phase 1 — Fair A/B Testing Warmup (`initial_ab_testing`):**  
   For the first `warmup_ab_rounds` (`15` rounds by default on showcase campaigns, round-robin `observations_count % len(available_routes)`), every uploaded banner receives equal impressions so a strong creative is never hidden by cold-start luck.
3. **Phase 2 — Automatic Handoff to Online RL (`ab_to_rl_handoff` -> `rl_live_optimization`):**  
   Once warmup completes, [`handle_live_inference_request()`](backend/app/services/routing_service.py) switches automatically to the active RL algorithm (`thompson_sampling`, `ucb`, `contextual_thompson_sampling`, `linucb`, `epsilon_greedy`, or `softmax`) and scores every available ad:
   $$\text{Selection Score}_i = \text{BanditScore}_i + 0.05 \times \frac{\text{AllocPct}_i}{100}$$
   The top-ranked creative is served immediately into the live website banner slot.
4. **Atomic Budget Reservation & Safety Fallback ([`budget_service.py`](backend/app/services/budget_service.py)):**  
   Before displaying an ad, `reserve_budget()` locks its estimated CPC inside `BudgetLedger`, and `settle_budget()` reconciles actual spend. If a banner hits a route/daily ceiling, traffic falls back automatically to the lowest-cost `is_fallback` banner or a zero-cost `budget_fallback` safety response (`chk_budget_never_overspent`).
5. **Real-Time Click Learning & Guardrailed Reallocation:**  
   Clicking **Click Ad (+1 Conversion)** (or running **Serve Next Live Visitor**, **Simulate 25/100 Visitors**, or **Auto-Stream**) triggers `record_feedback_and_update_policy()`, updating the chosen banner's `Beta(alpha, beta)` state and incrementing **Policy vN / Alloc vM**. `BudgetAllocationOptimizer` clamps future budget splits within **`[min_exploration_pct = 5%, max_route_allocation_pct = 75%]`** with **`max_step_delta_pct = 20%`** damping and exact **`Decimal("100.0000")`** normalization.
6. **Live Auto-Visualization, Top-3 Promotion & Executive Reports:**  
   Recharts bar charts (`Live CTR (%)` vs `Budget Share (%)`) update live alongside a **Top-1 Winner Spotlight**, one-click **`Auto-Promote Top 3 (85% Budget)`** (`[40%, 27%, 18%]` across top 3 when `>3` creatives exist, saving `15%` for exploration), and downloadable **`.pdf`**, **`.docx`**, and **`.tsv`** campaign reports.

---

## 3. Exact Platform Architecture: Where Live Routing Runs Across Every Screen

| Route / Screen | Backend Flow Used | Live Dynamic Routing Active? | What It Actually Does |
| :--- | :--- | :---: | :--- |
| **`/live-ad-feed`** | `handle_live_inference_request()` (`domain="live_ads"`) | **Yes** *(Bandit Selection + Allocation Blend + `BudgetAllocationOptimizer` + Atomic Ledger)* | Real-time website ad banner display, click feedback `{0, 1}`, CTR leaderboard, budget reallocation & Top-3 `85%` promotion. *(Does NOT run LLM RAG/Verifier DAG — bypassed at [`routing_service.py:161`](backend/app/services/routing_service.py#L161).)* |
| **`/live-routing`** | `handle_live_inference_request()` (`domain="ai_inference"`) | **Yes** *(Contextual Bandits + Full 6-Stage `execute_dynamic_computational_graph`)* | Dynamically routes AI prompts across small/RAG/reasoning/verifier models with Visual & AST tool nodes, confidence checks & auto-escalation. |
| **`/optimization`, `/results`, `/budget-management`** | `/api/v1/static/run`, `/static/compare`, `/static/graph-benchmark` | **Static / Batch Replay** | Uploads historical `{0, 1}` click CSVs, compares RL regret curves against A/B testing, and splits total spend via 6 static rank formulas. |
| **`/dashboard`, `/experiments`, `/analytics`, `/admin`** | Telemetry, Allocation History & Ledger APIs | **DB Monitoring & Control** | Real-time KPIs, `Policy vN / Alloc vM` history, allocation rollback, audit logs & multi-tenant org management. |

---

## 4. Dual Budget Allocation Engine & Static RL Comparison

### A. Static Historical Ad RL Benchmark (`10,000 × 10` Binary Click Matrix)
Even before spending money live, teams can upload any historical `{0, 1}` click dataset (or use built-in [`advertisement_ctr_binary.csv`](experiments/datasets/advertisement_ctr_binary.csv)) across all implemented models in [`simulation.py`](backend/app/ml/simulation.py) and [`bandit-algorithms.js`](frontend/src/lib/bandit-algorithms.js):

| Algorithm | How It Chooses Ads | CTR (`10k × 10`) | Total Clicks | Cumulative Regret | Convergence Round |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Thompson Sampling (Bayesian RL)** | Samples $\theta_i \sim \text{Beta}(1 + S_i,\; 1 + N_i - S_i)$, picks $\arg\max_i \theta_i$ | **`26.17%`** | **`2,617`** | **`78`** | **Round `184`** (`+109.2%` vs A/B) |
| **UCB1 (Deterministic RL)** | $\bar{r}_i + \sqrt{\frac{1.5 \ln(n+1)}{N_i}}$ (exploration bonus on under-tested ads) | `21.78%` | `2,178` | `517` | Round `342` (`+74.1%`) |
| **Epsilon-Greedy ($\varepsilon = 0.1$)** | Explores randomly `10%` of the time; picks top average `90%` | `20.37%` | `2,037` | `658` | Round `510` (`+62.8%`) |
| **Softmax (Boltzmann $\tau = 0.15$)** | Picks probabilistically proportional to $\exp((\bar{r}_i - \max_j \bar{r}_j)/\tau)$ | `16.66%` | `1,666` | `1,029` | Round `780` (`+33.2%`) |
| **Traditional A/B Testing** | Fixed equal $1/K$ (`10%` per ad) with zero adaptation | `12.51%` | `1,251` | `1,444` | Never adapts *(Baseline)* |

### B. 6 Static Campaign Budget Formulas (`/budget-management`, [`dataset_service.py`](backend/app/services/dataset_service.py))
`compute_rank_budget_allocation()` converts empirical ad rank (`rank = 0` for #1 down to `k - 1`) and `ctr_pct` into normalized `100%` campaign allocations (`$` / `₹`):
* **Thompson Sampling:** $(\text{ctr\_pct}_i)^{1.8} \times (k - \text{rank}_i)^{1.5}$ *(heavily concentrates budget on top winners)*
* **UCB1:** $\text{ctr\_pct}_i \times (k - \text{rank}_i)$
* **Epsilon-Greedy:** `9.0` for Rank 1 (`rank == 0`), `1.0 / max(1, k - 1)` for all remaining arms
* **Softmax:** $\exp(\min(\text{ctr\_pct}_i / 2.0,\; 20.0))$
* **Rank-Weighted:** $k - \text{rank}_i$
* **Traditional A/B:** `1.0` *(uniform `100% / k` split)*

---

## 5. Visual Case Study: How a Brand Like Coca-Cola Optimizes 10 Ads

Suppose **Coca-Cola** launches **10 different creatives (`Ad 1` – `Ad 10`)** and wants to see both **static simulation** and **live auto-optimizing website recommendation** *(illustrative 10-ad campaign example paired with verified `10k × 10` & 100-impression optimization behavior)*:

![Coca-Cola 10-Ad Optimization Case Study](docs/chart_cocacola_case_study.png)

1. **Offline Validation (`/optimization` & `/budget-management`):** Replaying a 10-ad `{0, 1}` dataset shows why Equal A/B stalls at `12.51%` (`10%` budget burned per ad) while Thompson Sampling finds winners by round `184` (`26.17%` CTR).
2. **Live Showcase Phase 1 (`/live-ad-feed`):** Coca-Cola uploads 10 banners. Phase 1 (`initial_ab_testing`) distributes starter impressions evenly so no sleeper creative is missed.
3. **Phase 2 Auto-Shifting & Promotion:** After handoff (`ab_to_rl_handoff`), live clicks feed `Beta(alpha, beta)` posteriors — surfacing top performers (e.g., *illustrative winners* `Ad 5: Coke Zero Chill`, `Ad 2: Match-Day Combo`, `Ad 8: Summer Ice Reel`), letting marketers lock **`85%`** of spend onto the **Top 3**, and generating `.pdf` / `.docx` / `.tsv` reports.

---

## 6. Verified Results & Benchmarks

### NeuroRoute Self-Optimizing AI Inference Graph (`/live-routing`)
Besides live advertising, [`graph_planner.py`](backend/app/ml/graph_planner.py) and [`graph_executor_service.py`](backend/app/services/graph_executor_service.py) replace fixed `Input → Large Model → Output` pipelines with an adaptive computational graph:

```mermaid
flowchart LR
    A["Input Prompt and Vision Cue"] --> B["ComplexityEstimator.assess()"]
    B --> C{"ComputationalGraphPlanner"}
    C -->|"Easy < 0.35 (~120 ms)"| D["Route A: Small Fast Model"]
    C -->|"Moderate < 0.70 (~600 ms)"| E["Optional Vision / TF-IDF RAG / AST Tool -> Route B"]
    C -->|"High Risk >= 0.70 (~2.5 s)"| F["Vision + RAG + Tool -> Reasoning + Verifier (Route C/D)"]
    D --> G["estimate_execution_confidence()"]
    E --> G
    F --> G
    G -->|"conf >= threshold"| H["Early Termination"]
    G -->|"conf < threshold"| I["Atomic Step Reservation (esc1/esc2) -> Auto-Escalate Tier"]
    I --> G
```

* **Per-Request Decisions Automated:** Selects model tier (`small` / `medium` / `reasoning`) informed by `OnlinePolicyRegistry` + SLA; checks retrieval need via TF-cosine `retrieve_rag_context()`; schedules Visual preprocessing (`needs_vision`); runs safe AST arithmetic & `spend=... revenue=...` ROI calculations ([`tools.py`](backend/app/ml/tools.py), zero `eval()`); attaches Cross-Verifier (`route-d-verified`) on high-risk inputs; reserves hop budgets atomically (`init`, `esc1`, `esc2`); and stops early when `confidence >= confidence_threshold`.
* **Multi-Objective Reward ([`reward_model.py`](backend/app/ml/reward_model.py)):**
  $$R = 0.60 \cdot \text{Quality} - 0.15 \cdot \min\left(1, \frac{\text{Latency}}{4000}\right) - 0.20 \cdot \min\left(1, \frac{\text{Cost}}{\$0.05}\right) - 0.35 \cdot \text{FailureFlag}$$

#### Measured Benchmark: `300` Mixed Queries, \$3.00 Budget Cap, `seed=42` ([`/api/v1/static/graph-benchmark`](backend/app/ml/simulation.py))
| Pipeline Strategy | Avg Quality | Avg Latency | Total Cost | Success Rate | Budget Used | Cumulative Reward |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `fixed_small_only` | `0.5802` | `120.0 ms` | `$0.3600` | `49.67%` | `12.0%` | `2.76` |
| `fixed_medium_rag` | `0.8359` | `600.0 ms` | `$1.4100` | `100.0%` | `47.0%` | `138.08` |
| `fixed_large_verified` | `0.4805` | `1282.35 ms` | `$2.9835` | `51.0%` | `99.45%` *(exhausted)* | `-61.15` |
| **`neuroroute_self_optimizing_graph`** | **`0.9034`** | `811.83 ms` | `$2.0318` | **`100.0%`** | `67.73%` | **`145.36 (+5.27% Lift)`** |

> Running the largest verified model on every request exhausts the \$3.00 budget at `51%` completion (`-61.15` reward). NeuroRoute early-terminates **94.33%** of queries, escalates **5.67%**, and achieves `0.9034` quality with `100%` completion.

---

## 7. Live System Screenshots

### Live Website Ad Creative Optimizer & Rebalanced CTR Leaderboard (`/live-ad-feed`)
![Live Ad Feed CTR Rebalance](docs/screenshots/SS2_LiveAdFeed_CTR_Rebalance.png)

### Top-1 Thompson Winner Spotlight & Top-3 85% Promotion Board (`/live-ad-feed`)
![Top-1 Winner and Top-3 Promotion Board](docs/screenshots/SS4_Top1_Winner_And_Top3_Promotion.png)

### Multi-Model RL vs. Traditional A/B Benchmark (`/optimization`)
![Optimization RL vs AB Comparison](docs/screenshots/SS3_Optimization_RL_Benchmark.png)

### NeuroRoute Self-Optimizing Graph & Multi-Hop Auto-Escalation (`/live-routing`)
![Live Routing Auto-Escalation](docs/screenshots/SS1_LiveRouting_AutoEscalation.png)

---

## 8. Live Supabase PostgreSQL Database (`18` RLS Tables & `7` Realtime Streams)

The Supabase schema ([`001`](supabase/migrations/001_initial_schema.sql), [`002`](supabase/migrations/002_rls_and_functions.sql), [`003`](supabase/migrations/003_dynamic_graph_and_automation.sql)) provisions **18 tenant-isolated tables** enforced by RLS helpers (`public.is_org_member(uuid)`, `public.is_org_admin(uuid)`), atomic Postgres `SELECT ... FOR UPDATE` RPCs (`reserve_experiment_budget()`, `reserve_experiment_budget_multihop()`), and **7 Realtime publication tables**.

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

| Domain | Tables (`18` Total) | Responsibility |
| :--- | :--- | :--- |
| **Auth & Tenant Isolation (`3`)** | `users_profiles`, `organizations`, `organization_members` | Org-scoped signup, RBAC, strict tenant isolation via `is_org_member()`. |
| **Static Dataset & Replay (`2`)** | `datasets`, `static_experiment_runs` | Stores uploaded `{0, 1}` CSV metadata and static RL comparisons. |
| **Experiments & Routing (`6`)** | `experiments`, `inference_routes`, `inference_requests`, `inference_results`, `feedback_events`, `graph_execution_traces` | Persists campaign/model domains (`live_ads` / `ai_inference`), ad creatives, arm selection, clicks & escalation traces. |
| **Online RL & Atomic Budget (`6`)** | `bandit_state`, `budgets`, `route_allocations`, `budget_ledger`, `optimization_runs`, `live_ctr_automation_events` | Persists Beta/LinUCB states, share splits, idempotent ledger entries (`idx_ledger_idempotency`), versions & sweeps. |
| **Security Audit (`1`)** | `audit_logs` | Organization admin action log (`is_org_admin()` protected). |

**7 Supabase Realtime Tables (`supabase_realtime`):** `budgets`, `inference_requests`, `inference_results`, `optimization_runs`, `route_allocations`, `graph_execution_traces`, `live_ctr_automation_events`.

---

## 9. Engineering Transparency & Codebase Map

### What Is 100% Real vs. Configurable Adapters
* **100% Real & Persisted Logic:** Online & static bandit algorithms (`OnlineThompsonSamplingPolicy`, `OnlineUCBPolicy`, `LinUCBPolicy`, `ContextualThompsonSamplingPolicy`), `BudgetAllocationOptimizer`, atomic `BudgetLedger` reserve/settle locking, Top-3 `85%` promotion, 6-stage `ComplexityEstimator` + `ComputationalGraphPlanner`, AST-safe math/ROI evaluation (`tools.py`), TF-cosine retrieval (`retrieve_rag_context`), multi-tenant org isolation, `.pdf`/`.docx`/`.tsv` exports, and **17/17 passing backend tests (`pytest -v`)**.
* **Explicitly Configurable Simulation & Provider Layer:**
  * `NEUROROUTE_PROVIDER_MODE=mock` uses deterministic latency/quality adapters (`deterministic_mock`) by default; live OpenAI & Gemini adapters in [`inference_service.py`](backend/app/services/inference_service.py) activate when `NEUROROUTE_PROVIDER_MODE=live` with API keys configured.
  * Multimodal planning models latency/cost scheduling rather than external image encoder weights, while `/live-ad-feed` `Simulate 25/100 Visitors` / `Auto-Stream` generate probabilistic clicks alongside manual **Click Ad (+1 Conversion)** / **Skip** interactions.
  * Local FastAPI dev defaults to SQLite WAL (`DATABASE_URL` in `.env.example`) until pointed at the remote Supabase Postgres URI.

### Exact Codebase Map
| Module Group | Key Files | Responsibilities |
| :--- | :--- | :--- |
| **Live Ad & Inference Router** | [`routing_service.py`](backend/app/services/routing_service.py), [`auto_stream_service.py`](backend/app/services/auto_stream_service.py) | Phase 1 A/B -> Phase 2 RL handoff, `0.05 × alloc_pct` blend, domain fork (`live_ads` vs `ai_inference`), streaming sweeps. |
| **RL Policies & Simulation** | [`thompson_sampling.py`](backend/app/ml/thompson_sampling.py), [`contextual_bandit.py`](backend/app/ml/contextual_bandit.py), [`ucb.py`](backend/app/ml/ucb.py), [`policy_registry.py`](backend/app/ml/policy_registry.py), [`simulation.py`](backend/app/ml/simulation.py) | Bayesian Beta posteriors, LinUCB, UCB1, static replay models & 300-query graph benchmark. |
| **NeuroRoute Graph Engine** | [`graph_planner.py`](backend/app/ml/graph_planner.py), [`graph_executor_service.py`](backend/app/services/graph_executor_service.py), [`tools.py`](backend/app/ml/tools.py), [`reward_model.py`](backend/app/ml/reward_model.py) | Complexity assessment, DAG generation, confidence escalation & AST/ROI calculator. |
| **Budget & Rebalancing** | [`budget_optimizer.py`](backend/app/ml/budget_optimizer.py), [`budget_service.py`](backend/app/services/budget_service.py), [`allocation_service.py`](backend/app/services/allocation_service.py), [`dataset_service.py`](backend/app/services/dataset_service.py) | Guardrailed bounds (`[5%, 75%]`, `20%` step), atomic `reserve_budget` / `settle_budget` & 6-mode static planner. |
| **FastAPI Routes & Next.js UI** | [`routes.py`](backend/app/api/v1/routes.py), [`inference.py`](backend/app/api/v1/inference.py), [`experiments.py`](backend/app/api/v1/experiments.py), [`budgets.py`](backend/app/api/v1/budgets.py), [`live-ad-feed/page.jsx`](frontend/src/app/live-ad-feed/page.jsx), [`live-routing/page.jsx`](frontend/src/app/live-routing/page.jsx) | Multi-image banner upload, live showcase, Top-3 board, `.pdf`/`.docx`/`.tsv` reports & graph UI. |
