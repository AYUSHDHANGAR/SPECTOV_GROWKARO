# NeuroRoute: Adaptive Inference Routing, Live Ad Budget Optimization & Online Learning Platform

NeuroRoute evolves **GrowKaro** from a static Multi-Armed Bandit ad-optimization prototype into a full-stack, multi-tenant **Adaptive AI Inference Routing & Live Advertisement Budget Optimization Platform**.

> Original GrowKaro project files in `d:\GROWKARO\` remain preserved unchanged.

## Key Capabilities
- **GrowKaro UI, Static Suite & 5-Algorithm Budget Allocation**: Preserves the GrowKaro frontend (`/growkaro-logo.svg`, `GrowScore` Hero, `/results`, `/optimization`, `/promotor-guide`, `/ad-creation`, `/admin`), Multi-Model RL vs. Traditional A/B suite, and interactive INR/USD budget allocation (`Thompson`, `UCB1`, `ε-Greedy`, `Softmax`, `Static A/B`).
- **Self-Optimizing AI Computational Graph (`domain="ai_inference"`)**: Dynamically plans and executes per-input pathways (`Input -> Complexity Estimator -> Model/Tool Graph Planner -> Vision/Audio + TF-IDF RAG + Safe AST Tools + Tiered Models + Verifier -> Confidence Check -> Early Termination / Automatic Escalation`) with atomic step-level budget reservations on `/live-routing`.
- **Dual Operational Modes (Explicitly Differentiated)**:
  - **Live Online Mode (`live_online`)**: Routes live AI queries across **Routes A–D** (Direct Small Model, RAG, Reasoning, Reasoning + Verification) OR live advertisement impressions across channels/creatives (`domain="live_ads"`), updates online bandit posteriors per feedback event, settles atomic spend ledger entries, and triggers periodic optimization checkpoints.
  - **Static Mode (`historical_replay` / `synthetic_simulation`)**: Preserves GrowKaro's CSV/XLSX binary `{0, 1}` upload & validation pipeline, replays the 10,000 × 10 CTR benchmark (`experiments/datasets/advertisement_ctr_binary.csv`), compares 6 bandit/baseline policies, and runs both the 6-strategy inference routing benchmark and the self-optimizing graph vs. fixed pipelines benchmark (`/api/v1/static/graph-benchmark`).
- **Online Learning**: Contextual Thompson Sampling, LinUCB, Normal-Inverse-Gamma Continuous Thompson Sampling, Beta-Bernoulli Thompson Sampling, and UCB1 with persisted `bandit_state` recovery across restarts.
- **Atomic Budget Controller**: Separate allocation controller enforcing total/daily budgets, per-request caps, per-route spending caps, minimum exploration floors, maximum concentration caps, gradual step damping, version rollbacks, and safe fallback on depletion.
- **Security & Isolation**: Supabase PostgreSQL schema + RLS migrations (`001_initial_schema.sql`, `002_rls_and_functions.sql`, `seed.sql`), server-side organization scoping, idempotent feedback deduplication, bounded rate limiting, and audit logs.

## Environment Parity (Required vs. Optional)

Copy templates before custom runs (never commit `.env` or `.env.local`):
- Backend: copy `NeuroRoute\.env.example` to `NeuroRoute\backend\.env`
- Frontend: copy `NeuroRoute\frontend\.env.example` to `NeuroRoute\frontend\.env.local`

| Variable | Scope | Local SQLite + Mock Mode | Supabase + Live LLM Mode |
| --- | --- | --- | --- |
| `DATABASE_URL` | Backend | Optional (defaults to `sqlite:///./neuroroute.db` WAL) | **Required**: Supabase PostgreSQL URI |
| `JWT_SECRET_KEY` | Backend | Optional dev default (override in prod) | **Required** (32+ char secret) |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY` | Backend + Frontend (`NEXT_PUBLIC_*`) | Optional | **Required** for Supabase Auth/Realtime |
| `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET` | Backend ONLY | Optional | **Required** for Supabase JWT validation |
| `NEUROROUTE_PROVIDER_MODE` | Backend | `mock` (default, explicit `deterministic_mock`) | `live` |
| `OPENAI_API_KEY` / `GEMINI_API_KEY` | Backend ONLY | Optional (blank uses `deterministic_mock`) | **Required** if `NEUROROUTE_PROVIDER_MODE=live` |
| `NEXT_PUBLIC_API_BASE_URL` | Frontend | `http://localhost:8000` (default) | Deployed FastAPI URL |

## Quick Local Setup
### 1. Backend (FastAPI + SQLAlchemy 2.x)
```powershell
cd d:\GROWKARO\NeuroRoute\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Frontend (Next.js 15 + React 19)
```powershell
cd d:\GROWKARO\NeuroRoute\frontend
npm install
npm run dev
```
Open `http://localhost:3000` (use **Fill Local Dev Demo Admin** with `admin@neuroroute.ai` on `/login`, or create an isolated organization on `/signup`).

### 3. Run Tests & Reproducible Benchmarks
```powershell
cd d:\GROWKARO\NeuroRoute\backend
.\.venv\Scripts\pytest.exe -v
.\.venv\Scripts\python.exe ..\experiments\benchmarks\run_benchmarks.py
```

### 4. Connect & Push Live to Supabase Cloud PostgreSQL
1. In your Supabase project **SQL Editor**, run the migration scripts in order:
   1. `supabase/migrations/001_initial_schema.sql` (16 core tables & indexes)
   2. `supabase/migrations/002_rls_and_functions.sql` (Row Level Security, Realtime, initial RPC)
   3. `supabase/migrations/003_dynamic_graph_and_automation.sql` (`graph_execution_traces`, `live_ctr_automation_events`, RLS, Realtime, multi-hop `reserve_experiment_budget`)
   4. Optional starter seed: `supabase/seed.sql`
2. Configure `backend/.env` (`DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`) and `frontend/.env.local` (`NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`).

## Local Verification vs. External Cloud Dependencies
- **Verified locally**: SQLite WAL schema parity (18 tables including `graph_execution_traces` and `live_ctr_automation_events`), 12-thread concurrent budget reservations, unit ML math, 5-algorithm budget split, live CTR optimization sweep, organization & experiment isolation, restart persistence, FastAPI REST endpoints, GrowKaro 10k×10 replay, synthetic routing & graph benchmarks, Next.js production build, and live UI routes.
- **Requires external infrastructure**: Applying `supabase/migrations/001..003` to a live Supabase PostgreSQL project (RLS enforcement under `auth.uid()` and Realtime websockets), live OpenAI/Gemini HTTP inference (`NEUROROUTE_PROVIDER_MODE=live`), and `docker compose up`.

See `docs/` for detailed architecture, API, database, ML, security, and deployment documentation.
