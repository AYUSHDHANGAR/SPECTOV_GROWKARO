-- NeuroRoute Migration 003: Self-Optimizing Computational Graph Traces, Live CTR Automation & Multi-Hop Budget Reservations

-- 17. Persisted Computational Graph Execution Traces (Input -> Complexity -> Graph -> Execution -> Confidence -> Escalation)
CREATE TABLE IF NOT EXISTS public.graph_execution_traces (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    experiment_id UUID NOT NULL REFERENCES public.experiments(id) ON DELETE CASCADE,
    request_id UUID NOT NULL UNIQUE REFERENCES public.inference_requests(id) ON DELETE CASCADE,
    tier TEXT NOT NULL CHECK (tier IN ('easy', 'moderate', 'high_risk')),
    complexity_score NUMERIC(6, 4) NOT NULL,
    primary_model_tier TEXT NOT NULL,
    confidence_score NUMERIC(6, 4) NOT NULL,
    confidence_threshold NUMERIC(6, 4) NOT NULL,
    escalations_count INTEGER NOT NULL DEFAULT 0 CHECK (escalations_count >= 0),
    termination_reason TEXT NOT NULL,
    planned_nodes JSONB NOT NULL DEFAULT '[]'::jsonb,
    execution_trace JSONB NOT NULL DEFAULT '[]'::jsonb,
    total_latency_ms NUMERIC(12, 3) NOT NULL DEFAULT 0,
    total_cost NUMERIC(14, 6) NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 18. Persisted Live CTR & Automation Optimization Events
CREATE TABLE IF NOT EXISTS public.live_ctr_automation_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    experiment_id UUID NOT NULL REFERENCES public.experiments(id) ON DELETE CASCADE,
    trigger_type TEXT NOT NULL,
    winning_route_key TEXT NOT NULL,
    winning_ctr_or_quality NUMERIC(8, 4) NOT NULL,
    ctr_lift_pct NUMERIC(8, 2) NOT NULL DEFAULT 0,
    action_taken TEXT NOT NULL,
    budget_snapshot JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_graph_traces_exp_created ON public.graph_execution_traces(experiment_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ctr_events_exp_created ON public.live_ctr_automation_events(experiment_id, created_at DESC);

ALTER TABLE public.graph_execution_traces ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.live_ctr_automation_events ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE schemaname = 'public' AND tablename = 'graph_execution_traces'
    ) THEN
        CREATE POLICY graph_traces_org_isolation ON public.graph_execution_traces
            FOR ALL USING (public.is_org_member(organization_id))
            WITH CHECK (public.is_org_member(organization_id));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE schemaname = 'public' AND tablename = 'live_ctr_automation_events'
    ) THEN
        CREATE POLICY ctr_events_org_isolation ON public.live_ctr_automation_events
            FOR ALL USING (public.is_org_member(organization_id))
            WITH CHECK (public.is_org_member(organization_id));
    END IF;
END $$;

-- Multi-hop idempotent atomic reservation parity with BudgetService.reserve_budget(..., step_tag=...)
CREATE OR REPLACE FUNCTION public.reserve_experiment_budget_multihop(
    p_experiment_id UUID,
    p_route_id UUID,
    p_request_id UUID,
    p_amount NUMERIC(14, 6),
    p_step_tag TEXT DEFAULT NULL
)
RETURNS TABLE(reserved BOOLEAN, remaining_after NUMERIC(14, 6), reason TEXT)
LANGUAGE plpgsql
SET search_path = public
AS $$
DECLARE
    v_budget public.budgets%ROWTYPE;
    v_today DATE := CURRENT_DATE;
    v_daily_spent NUMERIC(14, 6);
    v_idem_key TEXT := CASE
        WHEN p_step_tag IS NOT NULL AND length(p_step_tag) > 0
            THEN 'reserve:' || p_request_id::TEXT || ':' || p_step_tag
        ELSE 'reserve:' || p_request_id::TEXT
    END;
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

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_publication WHERE pubname = 'supabase_realtime') THEN
        IF NOT EXISTS (
            SELECT 1 FROM pg_publication_tables
            WHERE pubname = 'supabase_realtime' AND schemaname = 'public' AND tablename = 'graph_execution_traces'
        ) THEN
            ALTER PUBLICATION supabase_realtime ADD TABLE public.graph_execution_traces;
        END IF;

        IF NOT EXISTS (
            SELECT 1 FROM pg_publication_tables
            WHERE pubname = 'supabase_realtime' AND schemaname = 'public' AND tablename = 'live_ctr_automation_events'
        ) THEN
            ALTER PUBLICATION supabase_realtime ADD TABLE public.live_ctr_automation_events;
        END IF;
    END IF;
END $$;
