# NeuroRoute API Reference (`/api/v1`)

All endpoints (except `/health`, `/ready`, `/api/v1/auth/signup`, `/api/v1/auth/login`) require `Authorization: Bearer <jwt>`. Organization context is resolved strictly server-side from verified membership.

## Health
- `GET /health` — Service health & active provider mode (`mock` or `live`).
- `GET /ready` — Database `SELECT 1` readiness probe.

## Auth & Identity
- `POST /api/v1/auth/signup` — Creates user profile, organization workspace, and returns JWT tokens.
- `POST /api/v1/auth/login` — Authenticates email/password and returns JWT tokens.
- `POST /api/v1/auth/logout` — Records logout audit event.
- `GET /api/v1/me` — Returns current user profile and organization details.

## Experiments & Static Mode
- `POST /api/v1/experiments` — Create experiment (`ai_inference`, `live_ads`, or `static_ad_ctr`) + seed budget & routes.
- `GET /api/v1/experiments` — List organization experiments (`limit`, `offset`).
- `GET /api/v1/experiments/{id}` / `PATCH /api/v1/experiments/{id}`
- `POST /api/v1/experiments/{id}/{start|pause|resume|stop}`
- `POST /api/v1/static/datasets/upload` — Upload and validate CSV/XLSX matrix.
- `POST /api/v1/static/run` — Run historical replay or synthetic simulation (labeled `is_live_execution: false`).
- `POST /api/v1/static/compare` — Compare UCB1, Thompson Sampling, Epsilon-Greedy, Softmax, Random, Fixed.
- `GET /api/v1/static/benchmark-suite` — Reproducible 6-strategy synthetic routing benchmark.
- `GET /api/v1/experiments/{id}/report.pdf` — Download ReportLab PDF report.

## Live Routing, Feedback & Auto-Pilot
- `GET /api/v1/routes` / `POST /api/v1/routes` / `PATCH /api/v1/routes/{id}/availability`
- `POST /api/v1/inference` — Route, reserve budget atomically, execute route, settle cost, evaluate reward, update online bandit.
- `GET /api/v1/inference/{request_id}` — Fetch full decision & telemetry record.
- `POST /api/v1/inference/{request_id}/feedback` — Idempotent feedback update deduplicated by `idempotency_key`.
- `POST /api/v1/experiments/{id}/auto-stream/{start|stop}` & `GET .../status` — Automated live traffic runner.

## Budgets & Optimization Checkpoints
- `GET /api/v1/experiments/{id}/budget` / `PATCH /api/v1/experiments/{id}/budget`
- `POST /api/v1/experiments/{id}/allocation/optimize` — Manual trigger, manual override, or version rollback.
- `GET /api/v1/experiments/{id}/allocation/history`
- `GET /api/v1/experiments/{id}/ledger`

## Analytics & Admin
- `GET /api/v1/experiments/{id}/analytics` / `metrics` / `optimization-runs` / `stream` (SSE)
- `GET /api/v1/admin/overview` & `GET /api/v1/admin/audit-logs`
