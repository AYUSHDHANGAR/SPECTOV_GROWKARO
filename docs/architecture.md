# NeuroRoute System Architecture

NeuroRoute evolves GrowKaro's static Multi-Armed Bandit ad-optimization core into a multi-tenant, database-backed Adaptive AI Inference Routing & Live Advertisement Optimization platform.

## Architectural Layers

```
+-----------------------------------------------------------------------+
| Next.js 15 + React 19 + Recharts Frontend                             |
| - Dashboard (Live Auto-Pilot, Telemetry, Reward/Regret Charts)        |
| - Live Routing Console (Routes A-D & Live Ad Creatives + Feedback)    |
| - Static & Benchmark Lab (GrowKaro CSV/XLSX Replay + 6-Way Bench)     |
| - Budget Management (Caps, Manual/Auto Mode, Rollbacks, Ledger)       |
| - Admin Governance & Audit Logs                                       |
+-----------------------------------+-----------------------------------+
                                    | HTTPS REST (JWT / Supabase Auth) + SSE / Supabase Realtime
+-----------------------------------v-----------------------------------+
| FastAPI Backend (/api/v1)                                             |
| - SecurityMiddleware (Request ID, Size Cap, Bounded Rate Limiter)     |
| - Auth & Tenant Guard (Server-side org derivation; zero client trust) |
| - RoutingService -> InferenceService (Mock / OpenAI / Gemini + RAG)   |
| - RewardService (Normalized Multi-Objective + Quality Gate)           |
| - OnlineLearningService (Idempotent Feedback + BanditState Persistence|
| - BudgetService (Atomic Reserve / Settle / Release + Per-Route Caps)  |
| - AllocationService (Checkpoint Optimizer + Step Damping + Rollback)  |
+-----------------------------------+-----------------------------------+
                                    | SQLAlchemy 2.x (Numeric Precision)
+-----------------------------------v-----------------------------------+
| Supabase PostgreSQL (or SQLite WAL local dev)                         |
| - 16 Normalized Tables + RLS Policies + PL/pgSQL reserve_budget()     |
+-----------------------------------------------------------------------+
```

## Reuse from GrowKaro
- `backend/app/ml/simulation.py`: Refactored from GrowKaro `ml_models/` (`BanditModel`, `UCBModel`, `ThompsonSamplingModel`, `EpsilonGreedyModel`, `SoftmaxBanditModel`, `RandomBaselineModel`) + added `FixedRouteModel`.
- `backend/app/services/dataset_service.py`: Reuses `clean_and_validate_dataset`, `dataset_statistics`, rank-weighted budget formula, and `generate_static_insights`.
- `backend/app/api/v1/experiments.py`: Reuses ReportLab PDF export structure extended with live budget and route allocation telemetry.
- Frontend styling (`tailwind.config.js`, `globals.css` dark glass-panel palette) and Recharts visualization framework.
