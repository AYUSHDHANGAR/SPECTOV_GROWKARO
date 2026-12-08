-- NeuroRoute Seed Data (Safe for Local Development & Hackathon Demo)
-- Note: Replace UUIDs with auth.users IDs if binding to existing Supabase Auth accounts.

DO $$
DECLARE
    v_admin_id UUID := '11111111-1111-4111-8111-111111111111';
    v_org_id   UUID := '22222222-2222-4222-8222-222222222222';
    v_exp_inf  UUID := '33333333-3333-4333-8333-333333333333';
    v_exp_ads  UUID := '44444444-4444-4444-8444-444444444444';
    v_ra UUID := '55555555-5555-4555-8555-555555555501';
    v_rb UUID := '55555555-5555-4555-8555-555555555502';
    v_rc UUID := '55555555-5555-4555-8555-555555555503';
    v_rd UUID := '55555555-5555-4555-8555-555555555504';
    v_a1 UUID := '66666666-6666-4666-8666-666666666601';
    v_a2 UUID := '66666666-6666-4666-8666-666666666602';
    v_a3 UUID := '66666666-6666-4666-8666-666666666603';
    v_a4 UUID := '66666666-6666-4666-8666-666666666604';
BEGIN
    INSERT INTO public.users_profiles (user_id, email, display_name, role, default_organization_id)
    VALUES (v_admin_id, 'admin@neuroroute.ai', 'NeuroRoute Demo Admin', 'admin', v_org_id)
    ON CONFLICT (email) DO NOTHING;

    INSERT INTO public.organizations (id, owner_id, name, slug, plan, status)
    VALUES (v_org_id, v_admin_id, 'GrowKaro x NeuroRoute Lab', 'growkaro-neuroroute-lab', 'enterprise', 'active')
    ON CONFLICT (slug) DO NOTHING;

    INSERT INTO public.organization_members (organization_id, user_id, role)
    VALUES (v_org_id, v_admin_id, 'owner')
    ON CONFLICT (organization_id, user_id) DO NOTHING;

    INSERT INTO public.experiments (id, organization_id, created_by, name, domain, mode, algorithm, status, checkpoint_interval)
    VALUES
        (v_exp_inf, v_org_id, v_admin_id, 'Live Adaptive Inference Router (A-D)', 'ai_inference', 'live_online', 'contextual_thompson_sampling', 'running', 25),
        (v_exp_ads, v_org_id, v_admin_id, 'Live Ad Creative & Channel Budget Optimizer', 'live_ads', 'live_online', 'thompson_sampling', 'running', 25)
    ON CONFLICT (id) DO NOTHING;

    INSERT INTO public.budgets (organization_id, experiment_id, total_budget, daily_budget, remaining_amount, per_request_cost_limit, currency, budget_mode)
    VALUES
        (v_org_id, v_exp_inf, 100.000000, 25.000000, 100.000000, 5.000000, 'USD', 'automatic'),
        (v_org_id, v_exp_ads, 500.000000, 100.000000, 500.000000, 5.000000, 'USD', 'automatic')
    ON CONFLICT (experiment_id) DO NOTHING;

    INSERT INTO public.inference_routes (id, organization_id, experiment_id, route_key, name, provider, model, route_type, is_fallback, cost_parameters, configuration)
    VALUES
        (v_ra, v_org_id, v_exp_inf, 'route-a-small', 'Route A: Direct Small Model', 'deterministic_mock', 'mock-fast-small-v1', 'direct_small', true, '{"estimated_cost": 0.0012, "base_latency_ms": 240}', '{"tier": "fast", "supports_rag": false, "verifier": false}'),
        (v_rb, v_org_id, v_exp_inf, 'route-b-rag', 'Route B: Retrieval-Augmented Generation', 'deterministic_mock', 'rag+mock-fast-small-v1', 'rag', false, '{"estimated_cost": 0.0045, "base_latency_ms": 720}', '{"tier": "grounded", "supports_rag": true, "top_k": 2, "verifier": false}'),
        (v_rc, v_org_id, v_exp_inf, 'route-c-reasoning', 'Route C: Reasoning Model', 'deterministic_mock', 'mock-reasoning-pro-v1', 'reasoning', false, '{"estimated_cost": 0.0120, "base_latency_ms": 1550}', '{"tier": "reasoning", "supports_rag": false, "verifier": false}'),
        (v_rd, v_org_id, v_exp_inf, 'route-d-verified', 'Route D: Reasoning + Verification', 'deterministic_mock', 'mock-reasoning-pro-v1+verifier', 'reasoning_verified', false, '{"estimated_cost": 0.0195, "base_latency_ms": 2200}', '{"tier": "verified", "supports_rag": true, "verifier": true}'),
        (v_a1, v_org_id, v_exp_ads, 'ad-search-intent', 'Google Search High-Intent Ad', 'ad_network', 'search-text-v2', 'ad_creative', false, '{"estimated_cost": 0.032, "cpc_usd": 0.032, "base_latency_ms": 95}', '{"channel": "Google Search", "expected_ctr": 0.068, "target_intent": 0.85}'),
        (v_a2, v_org_id, v_exp_ads, 'ad-meta-reels', 'Meta Reels Dynamic Video Ad', 'ad_network', 'reels-hook-v3', 'ad_creative', false, '{"estimated_cost": 0.014, "cpc_usd": 0.014, "base_latency_ms": 75}', '{"channel": "Meta Reels", "expected_ctr": 0.052, "target_intent": 0.55}'),
        (v_a3, v_org_id, v_exp_ads, 'ad-ig-carousel', 'Instagram Carousel Product Showcase', 'ad_network', 'carousel-v1', 'ad_creative', false, '{"estimated_cost": 0.018, "cpc_usd": 0.018, "base_latency_ms": 80}', '{"channel": "Instagram", "expected_ctr": 0.039, "target_intent": 0.45}'),
        (v_a4, v_org_id, v_exp_ads, 'ad-native-fallback', 'Low-Cost Display & Native Fallback', 'ad_network', 'native-banner-v1', 'fallback', true, '{"estimated_cost": 0.004, "cpc_usd": 0.004, "base_latency_ms": 45}', '{"channel": "Google Display", "expected_ctr": 0.019, "target_intent": 0.25}')
    ON CONFLICT (organization_id, experiment_id, route_key) DO NOTHING;

    INSERT INTO public.route_allocations (organization_id, experiment_id, route_id, allocation_percentage, allocation_version, is_active)
    VALUES
        (v_org_id, v_exp_inf, v_ra, 25.0000, 1, true),
        (v_org_id, v_exp_inf, v_rb, 25.0000, 1, true),
        (v_org_id, v_exp_inf, v_rc, 25.0000, 1, true),
        (v_org_id, v_exp_inf, v_rd, 25.0000, 1, true),
        (v_org_id, v_exp_ads, v_a1, 25.0000, 1, true),
        (v_org_id, v_exp_ads, v_a2, 25.0000, 1, true),
        (v_org_id, v_exp_ads, v_a3, 25.0000, 1, true),
        (v_org_id, v_exp_ads, v_a4, 25.0000, 1, true)
    ON CONFLICT (experiment_id, route_id, allocation_version) DO NOTHING;
END $$;
