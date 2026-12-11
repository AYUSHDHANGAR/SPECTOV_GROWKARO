-- NeuroRoute Migration 004: Allow 'ab_to_rl_handoff' trigger_type & harden function search_path

DO $$
DECLARE
    v_constraint_name TEXT;
BEGIN
    SELECT c.conname INTO v_constraint_name
    FROM pg_constraint c
    JOIN pg_class t ON c.conrelid = t.oid
    JOIN pg_namespace n ON t.relnamespace = n.oid
    WHERE n.nspname = 'public'
      AND t.relname = 'optimization_runs'
      AND c.contype = 'c'
      AND pg_get_constraintdef(c.oid) LIKE '%trigger_type%';

    IF v_constraint_name IS NOT NULL THEN
        EXECUTE format('ALTER TABLE public.optimization_runs DROP CONSTRAINT %I', v_constraint_name);
    END IF;

    ALTER TABLE public.optimization_runs
        ADD CONSTRAINT chk_optimization_runs_trigger_type CHECK (
            trigger_type IN (
                'observation_checkpoint',
                'manual',
                'time_checkpoint',
                'safety_budget_trigger',
                'rollback',
                'ab_to_rl_handoff'
            )
        );
END $$;

ALTER FUNCTION public.reserve_experiment_budget(UUID, UUID, UUID, NUMERIC)
    SET search_path = public;
