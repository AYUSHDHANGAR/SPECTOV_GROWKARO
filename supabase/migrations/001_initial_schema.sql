-- NeuroRoute Migration 001: Core Relational Schema (Supabase PostgreSQL)
-- Strict numeric precision for currency, experiment isolation, idempotency, and telemetry persistence.

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. User Profiles (links 1:1 to Supabase auth.users when running in Supabase)
CREATE TABLE IF NOT EXISTS public.users_profiles (
    user_id UUID PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'operator' CHECK (role IN ('admin', 'operator', 'analyst', 'viewer')),
    password_hash TEXT NULL, -- Optional local fallback only; NULL when managed by Supabase Auth
    default_organization_id UUID NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 2. Organizations
CREATE TABLE IF NOT EXISTS public.organizations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id UUID NOT NULL REFERENCES public.users_profiles(user_id) ON DELETE RESTRICT,
    name TEXT NOT NULL,
    slug TEXT NOT NULL UNIQUE,
    plan TEXT NOT NULL DEFAULT 'pro' CHECK (plan IN ('free', 'pro', 'enterprise')),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended', 'archived')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 3. Organization Memberships (multi-user org isolation)
CREATE TABLE IF NOT EXISTS public.organization_members (
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users_profiles(user_id) ON DELETE CASCADE,
    role TEXT NOT NULL DEFAULT 'operator' CHECK (role IN ('owner', 'admin', 'operator', 'analyst', 'viewer')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (organization_id, user_id)
);

-- 4. Uploaded Datasets (Static CSV/XLSX CTR and reward matrices)
CREATE TABLE IF NOT EXISTS public.datasets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    created_by UUID NULL REFERENCES public.users_profiles(user_id) ON DELETE SET NULL,
    filename TEXT NOT NULL,
    stored_path TEXT NOT NULL,
    dataset_type TEXT NOT NULL DEFAULT 'binary_ctr' CHECK (dataset_type IN ('binary_ctr', 'continuous_reward', 'contextual_log')),
    rows INTEGER NOT NULL CHECK (rows > 0),
    columns INTEGER NOT NULL CHECK (columns > 0),
    ad_columns JSONB NOT NULL,
    reward_column TEXT NULL,
    statistics JSONB NOT NULL,
    validation_status TEXT NOT NULL DEFAULT 'valid',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 5. Experiments (Static Replay, Synthetic Simulation, Live AI Routing, Live Ad Optimization)
CREATE TABLE IF NOT EXISTS public.experiments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    created_by UUID NULL REFERENCES public.users_profiles(user_id) ON DELETE SET NULL,
    dataset_id UUID NULL REFERENCES public.datasets(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    domain TEXT NOT NULL DEFAULT 'ai_inference' CHECK (domain IN ('ai_inference', 'live_ads', 'static_ad_ctr')),
    mode TEXT NOT NULL CHECK (mode IN ('static_replay', 'synthetic_simulation', 'live_online')),
    algorithm TEXT NOT NULL CHECK (
        algorithm IN (
            'thompson_sampling',
            'contextual_thompson_sampling',
            'ucb',
            'linucb',
            'epsilon_greedy',
            'softmax',
            'random_baseline',
            'fixed_route'
        )
    ),
    configuration JSONB NOT NULL DEFAULT '{}'::jsonb,
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'running', 'paused', 'stopped', 'completed', 'failed')),
    policy_version INTEGER NOT NULL DEFAULT 1,
    allocation_version INTEGER NOT NULL DEFAULT 1,
    observations_count INTEGER NOT NULL DEFAULT 0,
    last_checkpoint_obs INTEGER NOT NULL DEFAULT 0,
    checkpoint_interval INTEGER NOT NULL DEFAULT 25 CHECK (checkpoint_interval >= 1),
    auto_optimize BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ NULL
);

-- 6. Inference & Ad Routes Registry
CREATE TABLE IF NOT EXISTS public.inference_routes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    experiment_id UUID NULL REFERENCES public.experiments(id) ON DELETE CASCADE,
    route_key TEXT NOT NULL,
    name TEXT NOT NULL,
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    route_type TEXT NOT NULL CHECK (
        route_type IN ('direct_small', 'rag', 'reasoning', 'reasoning_verified', 'ad_creative', 'fallback')
    ),
    configuration JSONB NOT NULL DEFAULT '{}'::jsonb,
    availability TEXT NOT NULL DEFAULT 'available' CHECK (
        availability IN ('available', 'degraded', 'unavailable', 'circuit_open')
    ),
    cost_parameters JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_fallback BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (organization_id, experiment_id, route_key)
);

-- 7. Inference Requests (Live & Replay Decision Log)
CREATE TABLE IF NOT EXISTS public.inference_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    experiment_id UUID NOT NULL REFERENCES public.experiments(id) ON DELETE CASCADE,
    execution_mode TEXT NOT NULL CHECK (
        execution_mode IN ('live_provider', 'deterministic_mock', 'historical_replay', 'synthetic_simulation')
    ),
    query_context JSONB NOT NULL,
    prompt_hash TEXT NOT NULL,
    selected_route_id UUID NOT NULL REFERENCES public.inference_routes(id) ON DELETE RESTRICT,
    policy_version INTEGER NOT NULL,
    allocation_version INTEGER NOT NULL,
    selection_reason JSONB NOT NULL DEFAULT '{}'::jsonb,
    reserved_cost NUMERIC(14, 6) NOT NULL DEFAULT 0 CHECK (reserved_cost >= 0),
    request_status TEXT NOT NULL DEFAULT 'pending' CHECK (
        request_status IN ('pending', 'reserved', 'executing', 'completed', 'failed', 'budget_fallback')
    ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 8. Inference Results (Actual Latency, Tokens, Cost, Quality, Component Rewards)
CREATE TABLE IF NOT EXISTS public.inference_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    request_id UUID NOT NULL UNIQUE REFERENCES public.inference_requests(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    response_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    quality_score NUMERIC(8, 6) NOT NULL CHECK (quality_score >= 0 AND quality_score <= 1),
    quality_source TEXT NOT NULL,
    latency_ms NUMERIC(12, 3) NOT NULL CHECK (latency_ms >= 0),
    token_usage JSONB NOT NULL DEFAULT '{}'::jsonb,
    actual_cost NUMERIC(14, 6) NOT NULL CHECK (actual_cost >= 0),
    success BOOLEAN NOT NULL,
    reward NUMERIC(10, 6) NOT NULL,
    reward_components JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 9. Feedback Events (Idempotent Online Updates)
CREATE TABLE IF NOT EXISTS public.feedback_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    experiment_id UUID NOT NULL REFERENCES public.experiments(id) ON DELETE CASCADE,
    request_id UUID NOT NULL REFERENCES public.inference_requests(id) ON DELETE CASCADE,
    event_type TEXT NOT NULL CHECK (
        event_type IN ('auto_evaluation', 'user_rating', 'ad_click', 'ad_conversion', 'verifier_check', 'manual_override')
    ),
    reward NUMERIC(10, 6) NOT NULL,
    quality_score NUMERIC(8, 6) NULL CHECK (quality_score IS NULL OR (quality_score >= 0 AND quality_score <= 1)),
    source TEXT NOT NULL,
    event_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    event_timestamp TIMESTAMPTZ NOT NULL DEFAULT now(),
    idempotency_key TEXT NOT NULL,
    UNIQUE (experiment_id, idempotency_key)
);

-- 10. Persisted Online Bandit State (Experiment + Route Isolated)
CREATE TABLE IF NOT EXISTS public.bandit_state (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    experiment_id UUID NOT NULL REFERENCES public.experiments(id) ON DELETE CASCADE,
    route_id UUID NOT NULL REFERENCES public.inference_routes(id) ON DELETE CASCADE,
    algorithm TEXT NOT NULL,
    state_json JSONB NOT NULL,
    model_version INTEGER NOT NULL DEFAULT 1,
    observations INTEGER NOT NULL DEFAULT 0,
    cumulative_reward NUMERIC(16, 6) NOT NULL DEFAULT 0,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (experiment_id, route_id, algorithm)
);

-- 11. Budgets (Numeric Monetary Precision — Never Float)
CREATE TABLE IF NOT EXISTS public.budgets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    experiment_id UUID NOT NULL UNIQUE REFERENCES public.experiments(id) ON DELETE CASCADE,
    total_budget NUMERIC(14, 6) NOT NULL CHECK (total_budget >= 0),
    daily_budget NUMERIC(14, 6) NOT NULL CHECK (daily_budget >= 0),
    spent_amount NUMERIC(14, 6) NOT NULL DEFAULT 0 CHECK (spent_amount >= 0),
    reserved_amount NUMERIC(14, 6) NOT NULL DEFAULT 0 CHECK (reserved_amount >= 0),
    remaining_amount NUMERIC(14, 6) NOT NULL CHECK (remaining_amount >= 0),
    daily_spent_amount NUMERIC(14, 6) NOT NULL DEFAULT 0 CHECK (daily_spent_amount >= 0),
    daily_reset_date DATE NOT NULL DEFAULT CURRENT_DATE,
    per_request_cost_limit NUMERIC(14, 6) NOT NULL DEFAULT 5.000000 CHECK (per_request_cost_limit >= 0),
    per_route_caps JSONB NOT NULL DEFAULT '{}'::jsonb,
    min_exploration_pct NUMERIC(6, 4) NOT NULL DEFAULT 0.0500 CHECK (min_exploration_pct >= 0 AND min_exploration_pct <= 0.5),
    max_route_allocation_pct NUMERIC(6, 4) NOT NULL DEFAULT 0.7500 CHECK (max_route_allocation_pct > 0 AND max_route_allocation_pct <= 1.0),
    currency TEXT NOT NULL DEFAULT 'USD',
    budget_mode TEXT NOT NULL DEFAULT 'automatic' CHECK (budget_mode IN ('automatic', 'manual', 'paused')),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_budget_never_overspent CHECK (spent_amount + reserved_amount <= total_budget + 0.000001)
);

-- 12. Versioned Route Allocations
CREATE TABLE IF NOT EXISTS public.route_allocations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    experiment_id UUID NOT NULL REFERENCES public.experiments(id) ON DELETE CASCADE,
    route_id UUID NOT NULL REFERENCES public.inference_routes(id) ON DELETE CASCADE,
    allocation_percentage NUMERIC(7, 4) NOT NULL CHECK (allocation_percentage >= 0 AND allocation_percentage <= 100),
    allocation_version INTEGER NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT true,
    effective_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (experiment_id, route_id, allocation_version)
);

-- 13. Immutable Budget Ledger (Reserve / Settle / Release / Top-up)
CREATE TABLE IF NOT EXISTS public.budget_ledger (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    experiment_id UUID NOT NULL REFERENCES public.experiments(id) ON DELETE CASCADE,
    route_id UUID NULL REFERENCES public.inference_routes(id) ON DELETE SET NULL,
    request_id UUID NULL REFERENCES public.inference_requests(id) ON DELETE SET NULL,
    transaction_type TEXT NOT NULL CHECK (
        transaction_type IN ('reserve', 'settle', 'release', 'topup', 'refund', 'cap_adjustment')
    ),
    amount NUMERIC(14, 6) NOT NULL,
    balance_after NUMERIC(14, 6) NOT NULL,
    idempotency_key TEXT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 14. Optimization Runs (Checkpoint History & Rationale)
CREATE TABLE IF NOT EXISTS public.optimization_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    experiment_id UUID NOT NULL REFERENCES public.experiments(id) ON DELETE CASCADE,
    trigger_type TEXT NOT NULL CHECK (
        trigger_type IN ('observation_checkpoint', 'manual', 'time_checkpoint', 'safety_budget_trigger', 'rollback', 'ab_to_rl_handoff')
    ),
    observations_processed INTEGER NOT NULL,
    previous_allocation JSONB NOT NULL,
    new_allocation JSONB NOT NULL,
    policy_version INTEGER NOT NULL,
    allocation_version INTEGER NOT NULL,
    rationale TEXT NOT NULL,
    metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 15. Static Experiment Runs (GrowKaro Historical Replay & Synthetic Simulation Persistence)
CREATE TABLE IF NOT EXISTS public.static_experiment_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    experiment_id UUID NOT NULL REFERENCES public.experiments(id) ON DELETE CASCADE,
    dataset_id UUID NULL REFERENCES public.datasets(id) ON DELETE SET NULL,
    algorithm TEXT NOT NULL,
    execution_mode TEXT NOT NULL CHECK (execution_mode IN ('historical_replay', 'synthetic_simulation')),
    total_reward NUMERIC(16, 6) NOT NULL,
    ctr_or_mean_reward NUMERIC(10, 6) NOT NULL,
    regret NUMERIC(16, 6) NOT NULL,
    best_arm TEXT NOT NULL,
    budget_allocation JSONB NOT NULL DEFAULT '[]'::jsonb,
    insights JSONB NOT NULL DEFAULT '[]'::jsonb,
    payload JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 16. Audit Logs
CREATE TABLE IF NOT EXISTS public.audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NULL REFERENCES public.organizations(id) ON DELETE SET NULL,
    actor_id UUID NULL REFERENCES public.users_profiles(user_id) ON DELETE SET NULL,
    action TEXT NOT NULL,
    resource TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Performance Indexes
CREATE INDEX IF NOT EXISTS idx_org_members_user ON public.organization_members(user_id);
CREATE INDEX IF NOT EXISTS idx_experiments_org_status ON public.experiments(organization_id, status);
CREATE INDEX IF NOT EXISTS idx_routes_exp ON public.inference_routes(experiment_id, availability);
CREATE INDEX IF NOT EXISTS idx_requests_exp_created ON public.inference_requests(experiment_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_requests_org_created ON public.inference_requests(organization_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_results_org_created ON public.inference_results(organization_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_feedback_exp_ts ON public.feedback_events(experiment_id, event_timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_ledger_exp_created ON public.budget_ledger(experiment_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_opt_runs_exp_created ON public.optimization_runs(experiment_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_org_ts ON public.audit_logs(organization_id, timestamp DESC);
CREATE UNIQUE INDEX IF NOT EXISTS idx_ledger_idempotency ON public.budget_ledger(experiment_id, idempotency_key) WHERE idempotency_key IS NOT NULL;
