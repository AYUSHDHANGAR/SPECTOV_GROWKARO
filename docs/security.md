# Security & Reliability Controls

- **Authentication**: Supports both Supabase Auth JWT (`SUPABASE_JWT_SECRET`) and standalone HS256 JWT (`bcrypt` password hashes).
- **Organization Isolation**: Every query filters by `actor.organization.id` derived strictly server-side from `organization_members`. Cross-tenant probes return `403`/`404`.
- **PostgreSQL RLS**: Enabled on all 16 tables in `002_rls_and_functions.sql`.
- **Secrets**: `SUPABASE_SERVICE_ROLE_KEY` and model provider API keys are backend-only environment variables.
- **Privacy**: By default (`PROMPT_RETENTION_MODE=hash_only`), raw prompts are SHA-256 hashed (`prompt_hash`) and never persisted verbatim.
- **Reliability**: Atomic budget reservation prevents concurrent overspending; circuit breaker (`3` consecutive provider failures -> 30s open state) plus hard budget exhaustion fallback route ensure zero unhandled crashes.
- **Middleware**: `SecurityAndTelemetryMiddleware` attaches `X-Request-ID`, security headers (`nosniff`, `DENY`, `no-store`), payload size caps, and a bounded sliding-window rate limiter.
