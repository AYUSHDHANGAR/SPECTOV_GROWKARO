-- NeuroRoute Migration 002: Row Level Security (RLS), Organization Isolation, Realtime & Atomic Budget Functions

-- Helper function: checks whether the authenticated Supabase user belongs to an organization
CREATE OR REPLACE FUNCTION public.is_org_member(org_id UUID)
RETURNS BOOLEAN
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.organization_members m
        WHERE m.organization_id = org_id
          AND m.user_id = (SELECT auth.uid())
    )
    OR EXISTS (
        SELECT 1
        FROM public.organizations o
        WHERE o.id = org_id
          AND o.owner_id = (SELECT auth.uid())
    );
$$;

CREATE OR REPLACE FUNCTION public.is_org_admin(org_id UUID)
RETURNS BOOLEAN
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.organization_members m
        WHERE m.organization_id = org_id
          AND m.user_id = (SELECT auth.uid())
          AND m.role IN ('owner', 'admin')
    )
    OR EXISTS (
        SELECT 1
        FROM public.organizations o
        WHERE o.id = org_id
          AND o.owner_id = (SELECT auth.uid())
    );
$$;

-- Enable RLS on all tenant-scoped tables
ALTER TABLE public.users_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.organization_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.datasets ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.experiments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.inference_routes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.inference_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.inference_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.feedback_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.bandit_state ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.budgets ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.route_allocations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.budget_ledger ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.optimization_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.static_experiment_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;

-- Policies for users_profiles
CREATE POLICY users_profiles_self_select ON public.users_profiles
    FOR SELECT USING (user_id = (SELECT auth.uid()));
CREATE POLICY users_profiles_self_update ON public.users_profiles
    FOR UPDATE USING (user_id = (SELECT auth.uid()));

-- Policies for organizations & memberships
CREATE POLICY orgs_member_select ON public.organizations
    FOR SELECT USING (public.is_org_member(id));
CREATE POLICY orgs_owner_update ON public.organizations
    FOR UPDATE USING (owner_id = (SELECT auth.uid()));
CREATE POLICY org_members_select ON public.organization_members
    FOR SELECT USING (public.is_org_member(organization_id));

-- Tenant-isolated read/write policies across all experiment/telemetry/budget tables
CREATE POLICY datasets_org_isolation ON public.datasets
    FOR ALL USING (public.is_org_member(organization_id))
    WITH CHECK (public.is_org_member(organization_id));

CREATE POLICY experiments_org_isolation ON public.experiments
    FOR ALL USING (public.is_org_member(organization_id))
    WITH CHECK (public.is_org_member(organization_id));

CREATE POLICY routes_org_isolation ON public.inference_routes
    FOR ALL USING (public.is_org_member(organization_id))
    WITH CHECK (public.is_org_member(organization_id));

CREATE POLICY requests_org_isolation ON public.inference_requests
    FOR ALL USING (public.is_org_member(organization_id))
    WITH CHECK (public.is_org_member(organization_id));

CREATE POLICY results_org_isolation ON public.inference_results
    FOR ALL USING (public.is_org_member(organization_id))
    WITH CHECK (public.is_org_member(organization_id));

CREATE POLICY feedback_org_isolation ON public.feedback_events
    FOR ALL USING (public.is_org_member(organization_id))
    WITH CHECK (public.is_org_member(organization_id));

CREATE POLICY bandit_state_org_isolation ON public.bandit_state
    FOR ALL USING (public.is_org_member(organization_id))
    WITH CHECK (public.is_org_member(organization_id));

CREATE POLICY budgets_org_isolation ON public.budgets
    FOR ALL USING (public.is_org_member(organization_id))
    WITH CHECK (public.is_org_member(organization_id));

CREATE POLICY allocations_org_isolation ON public.route_allocations
    FOR ALL USING (public.is_org_member(organization_id))
    WITH CHECK (public.is_org_member(organization_id));

CREATE POLICY ledger_org_select ON public.budget_ledger
    FOR SELECT USING (public.is_org_member(organization_id));

CREATE POLICY opt_runs_org_select ON public.optimization_runs
    FOR SELECT USING (public.is_org_member(organization_id));

CREATE POLICY static_runs_org_isolation ON public.static_experiment_runs
    FOR ALL USING (public.is_org_member(organization_id))
    WITH CHECK (public.is_org_member(organization_id));

CREATE POLICY audit_logs_org_admin_select ON public.audit_logs
    FOR SELECT USING (organization_id IS NOT NULL AND public.is_org_admin(organization_id));

-- Atomic PostgreSQL Budget Reservation Function (Parity with budget_service.py)
CREATE OR REPLACE FUNCTION public.reserve_experiment_budget(
    p_experiment_id UUID,
    p_route_id UUID,
    p_request_id UUID,
    p_amount NUMERIC(14, 6)
)
RETURNS TABLE(reserved BOOLEAN, remaining_after NUMERIC(14, 6), reason TEXT)
LANGUAGE plpgsql
SET search_path = public
AS $$
DECLARE
    v_budget public.budgets%ROWTYPE;
    v_today DATE := CURRENT_DATE;
    v_daily_spent NUMERIC(14, 6);
    v_idem_key TEXT := 'reserve:' || p_request_id::TEXT;
    v_route_key TEXT;
    v_route_cap NUMERIC(14, 6);
    v_route_spend NUMERIC(14, 6);
BEGIN
    SELECT * INTO v_budget
    FROM public.budgets
    WHERE experiment_id = p_experiment_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN QUERY SELECT FALSE, 0.000000::NUMERIC(14, 6), 'budget_not_found';
        RETURN;
    END IF;

    IF v_budget.budget_mode = 'paused' THEN
        RETURN QUERY SELECT FALSE, v_budget.remaining_amount, 'budget_paused';
        RETURN;
    END IF;

    IF EXISTS (
        SELECT 1 FROM public.budget_ledger
        WHERE experiment_id = p_experiment_id AND idempotency_key = v_idem_key
    ) THEN
        RETURN QUERY SELECT TRUE, v_budget.remaining_amount, 'already_reserved';
        RETURN;
    END IF;

    v_daily_spent := CASE WHEN v_budget.daily_reset_date < v_today THEN 0 ELSE v_budget.daily_spent_amount END;

    IF v_budget.per_request_cost_limit > 0 AND p_amount > v_budget.per_request_cost_limit THEN
        RETURN QUERY SELECT FALSE, v_budget.remaining_amount, 'exceeds_per_request_cost_limit';
        RETURN;
    END IF;

    IF v_budget.remaining_amount < p_amount THEN
        RETURN QUERY SELECT FALSE, v_budget.remaining_amount, 'total_budget_exhausted';
        RETURN;
    END IF;

    IF (v_daily_spent + v_budget.reserved_amount + p_amount) > v_budget.daily_budget THEN
        RETURN QUERY SELECT FALSE, v_budget.remaining_amount, 'daily_budget_exhausted';
        RETURN;
    END IF;

    SELECT route_key INTO v_route_key FROM public.inference_routes WHERE id = p_route_id;
    IF v_budget.per_route_caps ? p_route_id::TEXT THEN
        v_route_cap := (v_budget.per_route_caps ->> p_route_id::TEXT)::NUMERIC(14, 6);
    ELSIF v_route_key IS NOT NULL AND (v_budget.per_route_caps ? v_route_key) THEN
        v_route_cap := (v_budget.per_route_caps ->> v_route_key)::NUMERIC(14, 6);
    ELSE
        v_route_cap := NULL;
    END IF;

    IF v_route_cap IS NOT NULL THEN
        SELECT COALESCE(SUM(
            CASE
                WHEN transaction_type IN ('reserve', 'settle') THEN amount
                WHEN transaction_type IN ('release', 'refund') THEN -amount
                ELSE 0
            END
        ), 0) INTO v_route_spend
        FROM public.budget_ledger
        WHERE experiment_id = p_experiment_id AND route_id = p_route_id;

        IF GREATEST(0, v_route_spend) + p_amount > v_route_cap THEN
            RETURN QUERY SELECT FALSE, v_budget.remaining_amount, 'per_route_cap_exhausted';
            RETURN;
        END IF;
    END IF;

    UPDATE public.budgets
    SET reserved_amount = reserved_amount + p_amount,
        remaining_amount = remaining_amount - p_amount,
        daily_spent_amount = v_daily_spent,
        daily_reset_date = v_today,
        updated_at = now()
    WHERE id = v_budget.id;

    INSERT INTO public.budget_ledger (
        organization_id, experiment_id, route_id, request_id,
        transaction_type, amount, balance_after, idempotency_key
    ) VALUES (
        v_budget.organization_id, p_experiment_id, p_route_id, p_request_id,
        'reserve', p_amount, v_budget.remaining_amount - p_amount,
        v_idem_key
    );

    RETURN QUERY SELECT TRUE, (v_budget.remaining_amount - p_amount)::NUMERIC(14, 6), 'reserved';
END;
$$;

-- Enable Supabase Realtime publications for live dashboard streaming
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_publication WHERE pubname = 'supabase_realtime') THEN
        ALTER PUBLICATION supabase_realtime ADD TABLE
            public.inference_requests,
            public.inference_results,
            public.budgets,
            public.route_allocations,
            public.optimization_runs;
    END IF;
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;
