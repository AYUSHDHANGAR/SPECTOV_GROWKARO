# NeuroRoute Database Design (Supabase PostgreSQL)

Migrations live in `supabase/migrations/`:
- `001_initial_schema.sql` — Tables, foreign keys, `NUMERIC(14,6)` monetary precision, check constraints, idempotency unique indexes.
- `002_rls_and_functions.sql` — Row Level Security (`is_org_member()`, `is_org_admin()`), Supabase Realtime publications, and PL/pgSQL `reserve_experiment_budget()`.
- `supabase/seed.sql` — Optional demo organization & experiment seed.

## Key Integrity Guarantees
1. **No Floating-Point Money**: `budgets`, `budget_ledger`, `inference_requests.reserved_cost`, and `inference_results.actual_cost` use `NUMERIC(14, 6)` in PostgreSQL and `Decimal` in Python.
2. **Idempotency**: `feedback_events` enforces `UNIQUE (experiment_id, idempotency_key)` and `budget_ledger` enforces unique idempotency keys per transaction type.
3. **Tenant Isolation**: Every domain table includes `organization_id` protected by RLS (`auth.uid()` membership) and enforced server-side on every FastAPI endpoint.
